#include "direct_host.hpp"

#include <algorithm>
#include <random>

namespace gsf::net {
namespace {
constexpr auto kConnectTime = std::chrono::seconds(30);
constexpr auto kStatusInterval = std::chrono::minutes(5);
constexpr auto kHousekeepingInterval = std::chrono::seconds(30);
constexpr auto kDropDelay = std::chrono::milliseconds(500);  // lets a refusal arrive
constexpr size_t kMaxWaiting = 16 << 20;  // a client this far behind is dropped
}  // namespace

DirectHost::DirectHost(World& world, DirectHostOptions options)
    : options_(std::move(options)),
      host_(
          world, options_.host, options_.playerName,
          [this](ConnectionId id, Channel channel, ByteView message) {
            const auto it = peers_.find(id);
            if (it != peers_.end()) it->second.link->send(channel, message);
          },
          [this](ConnectionId id) { dropping_.emplace_back(id, Clock::now() + kDropDelay); }, makeToken) {
  if (options_.openRouterPort && options_.localPort == 0) {
    // Below the range that systems hand out by themselves or reserve.
    options_.localPort = static_cast<uint16_t>(20000 + std::random_device{}() % 10000);
    routerPort_ = std::make_unique<RouterPort>(options_.localPort, [this](const RouterPort::Result& result) {
      mailbox_.post([this, result] {
        publicAddress_ = result.address;
        options_.publicPort = result.port;
        routerStatus_ = result.open ? "open at " + result.address + ":" + std::to_string(result.port) : "not open: " + result.problem;
      });
    });
  }
  openService();
}

DirectHost::~DirectHost() {
  routerPort_.reset();
  service_.reset();
  peers_.clear();
}

SessionToken DirectHost::makeToken() {
  // random_device is the operating system's secure source on Windows and Linux.
  std::random_device random;
  SessionToken token;
  for (uint8_t& b : token) b = static_cast<uint8_t>(random());
  return token;
}

void DirectHost::openService() {
  const std::string url =
      room_.empty() ? options_.service + "/rooms/new?game=" + urlEncode(options_.game) +
                          "&name=" + urlEncode(options_.roomName) + "&max=" + std::to_string(options_.host.maxPlayers) +
                          (options_.listed ? "" : "&unlisted")
                    : options_.service + "/rooms/" + room_ + "?key=" + key_;
  retryAt_ = Clock::time_point::max();
  service_ = std::make_unique<ServiceSocket>(
      mailbox_, url,
      ServiceSocket::Events{[this](const Json& m) { onService(m); },
                            [this] {
                              // Direct links are unaffected; only new joins wait for this.
                              // If the room is gone for good, open a new one.
                              if (!serviceUp_ && !room_.empty() && retryDelay_ >= std::chrono::seconds(32)) room_.clear();
                              serviceUp_ = false;
                              retryAt_ = Clock::now() + retryDelay_;
                              retryDelay_ = std::min(retryDelay_ * 2, std::chrono::seconds(60));
                            }});
}

void DirectHost::onService(const Json& m) {
  try {
    const std::string type = m.value("t", "");
    if (type == "welcome") {
      room_ = m.at("room").get<std::string>();
      key_ = m.at("key").get<std::string>();
      iceServers_ = parseIceServers(m.at("ice"));
      serviceUp_ = true;
      retryDelay_ = std::chrono::seconds(1);
      nextStatus_ = {};
    } else if (type == "signal") {
      const std::string client = m.at("from").get<std::string>();
      const Json& data = m.at("data");
      if (data.contains("sdp")) return addPeer(client, data);
      // Newest first: after a retry the older link is finished with.
      for (auto it = peers_.rbegin(); it != peers_.rend(); ++it) {
        if (it->second.client == client) return it->second.link->accept(data);
      }
    }
  } catch (const std::exception&) {
    // Not in the expected form; ignore it.
  }
}

void DirectHost::addPeer(const std::string& client, const Json& offer) {
  if (closed_ || peers_.size() >= options_.host.maxPlayers * 4) return;
  const ConnectionId id = nextConnection_++;
  LinkOptions link;
  link.iceServers = iceServers_;
  link.localPort = options_.localPort;
  link.publicPort = options_.publicPort;
  link.publicAddress = publicAddress_;
  PeerLink::Events events;
  events.signal = [this, client](const Json& data) {
    if (service_) service_->send({{"t", "signal"}, {"to", client}, {"data", data}});
  };
  events.opened = [this, id] { host_.connected(id); };
  events.closed = [this, id] { dropping_.emplace_back(id, Clock::now()); };
  events.message = [this, id](Channel channel, ByteView message) { host_.receive(id, channel, message); };
  Peer& peer = peers_[id];
  peer.client = client;
  peer.created = Clock::now();
  peer.link = std::make_unique<PeerLink>(mailbox_, link, false, std::move(events));
  peer.link->accept(offer);
}

void DirectHost::removePeer(ConnectionId id) {
  host_.disconnected(id);
  peers_.erase(id);
}

void DirectHost::update() {
  mailbox_.run();
  if (!closed_) host_.step();

  const auto now = Clock::now();
  std::vector<ConnectionId> gone;
  std::erase_if(dropping_, [&](const auto& d) {
    if (d.second > now) return false;
    gone.push_back(d.first);
    return true;
  });
  for (const auto& [id, peer] : peers_) {
    if (!peer.link->isOpen() && now - peer.created > kConnectTime) gone.push_back(id);
    if (peer.link->waitingBytes() > kMaxWaiting) gone.push_back(id);
  }
  for (const ConnectionId id : gone) removePeer(id);

  if (closed_) return;
  if (now >= retryAt_) openService();
  if (serviceUp_) {
    const auto players = host_.players();
    const size_t online = static_cast<size_t>(std::count_if(players.begin(), players.end(), [](const auto& p) { return p.connected; }));
    if (online != reportedPlayers_ || now >= nextStatus_) {
      reportedPlayers_ = online;
      nextStatus_ = now + kStatusInterval;
      service_->send({{"t", "status"}, {"players", online}});
    }
  }
  if (now >= nextHousekeeping_) housekeeping();
}

void DirectHost::housekeeping() {
  nextHousekeeping_ = Clock::now() + kHousekeepingInterval;
  if (!serviceUp_) return;
  service_->keepAlive();
  for (auto& [id, peer] : peers_) {
    // What we send is what the relay delivers to the client, and that is
    // the direction Cloudflare counts.
    if (peer.link->isOpen() && peer.link->isRelayed()) {
      service_->send({{"t", "relayUsed"}, {"client", peer.client}, {"bytes", peer.link->bytesSent()}});
    }
  }
}

void DirectHost::close(std::string_view reason) {
  if (closed_) return;
  closed_ = true;
  host_.close(reason);
  if (serviceUp_) service_->send({{"t", "close"}});
}

}  // namespace gsf::net

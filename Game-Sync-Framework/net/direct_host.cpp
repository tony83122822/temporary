#include "direct_host.hpp"

#include <algorithm>
#include <random>

#include "player_relay.hpp"

namespace gsf::net {
namespace {
constexpr auto kConnectTime = std::chrono::seconds(30);
constexpr auto kStatusInterval = std::chrono::minutes(5);
constexpr auto kHousekeepingInterval = std::chrono::seconds(30);
constexpr auto kDropDelay = std::chrono::milliseconds(500);  // lets a refusal arrive
constexpr size_t kMaxWaiting = 16 << 20;  // a client this far behind is dropped

// The ICE user name fragment in a session description.
std::string iceName(const std::string& sdp) {
  constexpr std::string_view kLabel = "a=ice-ufrag:";
  const size_t at = sdp.find(kLabel);
  if (at == std::string::npos) return "";
  const size_t from = at + kLabel.size();
  return sdp.substr(from, sdp.find_first_of("\r\n", from) - from);
}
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
    options_.localPort = RouterPorts::pick();
    routerPorts_ = std::make_unique<RouterPorts>(options_.localPort, 1, [this](const RouterPorts::Result& result) {
      mailbox_.post([this, result] {
        publicAddress_ = result.address;
        routerStatus_ = result.open ? "open at " + result.address + ":" + std::to_string(options_.localPort) : "not open: " + result.problem;
      });
    });
  }
  openService();
}

DirectHost::~DirectHost() {
  routerPorts_.reset();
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
      if (!options_.relayCode.empty()) service_->send({{"t", "allowRelay"}, {"code", options_.relayCode}});
    } else if (type == "relayAllowed") {
      relayStatus_ = m.at("ok").get<bool>() ? "allowed" : "refused: wrong code";
    } else if (type == "signal") {
      const std::string client = m.at("from").get<std::string>();
      const Json& data = m.at("data");
      if (data.contains("sdp")) return addPeer(client, data);
      if (data.contains("wantRelay")) return offerRelay(client);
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
  events.signal = [this, id, client](const Json& data) {
    if (service_) service_->send({{"t", "signal"}, {"to", client}, {"data", data}});
    if (data.contains("sdp")) startRelay(id, data);
  };
  events.control = [this, id](const Json& m) { onControl(id, m); };
  events.opened = [this, id] { host_.connected(id); };
  events.closed = [this, id] { dropping_.emplace_back(id, Clock::now()); };
  events.message = [this, id](Channel channel, ByteView message) { host_.receive(id, channel, message); };
  Peer& peer = peers_[id];
  peer.client = client;
  peer.created = Clock::now();
  peer.offer = offer.at("sdp").get<std::string>();
  if (auto reservation = reserved_.extract(client)) peer.via = reservation.mapped();
  peer.link = std::make_unique<PeerLink>(mailbox_, link, false, std::move(events));
  peer.link->accept(offer);
}

void DirectHost::removePeer(ConnectionId id) {
  host_.disconnected(id);
  const auto it = peers_.find(id);
  if (it == peers_.end()) return;
  const std::optional<Lane> via = it->second.via;
  peers_.erase(it);
  if (via) release(*via);
}

void DirectHost::onControl(ConnectionId id, const Json& m) {
  try {
    if (m.value("t", "") != "canRelay") return;
    Peer& peer = peers_.at(id);
    const std::string address = m.at("address").get<std::string>();
    const int port = m.at("port").get<int>(), lanes = m.at("lanes").get<int>();
    // The address goes into a candidate line, so accept digits and dots only.
    if (address.size() > 15 || address.find_first_not_of("0123456789.") != std::string::npos) return;
    if (!peer.laneUsed.empty() || lanes < 1 || lanes > 8 || port < 1024 || port + lanes * 2 > 65535) return;
    peer.relayAddress = address;
    peer.relayPort = static_cast<uint16_t>(port);
    peer.laneUsed.assign(static_cast<size_t>(lanes), false);
  } catch (const std::exception&) {
    // Not in the expected form; ignore it.
  }
}

// A player could not connect directly. Looks for another player to go through.
void DirectHost::offerRelay(const std::string& client) {
  if (const auto old = reserved_.extract(client)) release(old.mapped());
  Json answer = nullptr;
  for (auto& [id, peer] : peers_) {
    const auto lane = std::find(peer.laneUsed.begin(), peer.laneUsed.end(), false);
    if (lane == peer.laneUsed.end() || peer.client == client || !peer.link->isOpen()) continue;
    *lane = true;
    const auto number = static_cast<size_t>(lane - peer.laneUsed.begin());
    reserved_[client] = {id, number, Clock::now()};
    answer = {{"address", peer.relayAddress}, {"port", peer.relayPort + number * 2 + PlayerRelay::kPlayerEnd}};
    break;
  }
  service_->send({{"t", "signal"}, {"to", client}, {"data", {{"relay", answer}}}});
}

// Both ends of the new link are known, so tell the relaying player whose
// packets to pass on, and tell each end where to send them.
void DirectHost::startRelay(ConnectionId id, const Json& answer) {
  Peer& peer = peers_.at(id);
  if (!peer.via) return;
  const auto relay = peers_.find(peer.via->relay);
  if (relay == peers_.end()) return;
  const std::string theirs = iceName(peer.offer), ours = iceName(answer.at("sdp").get<std::string>());
  const auto port = static_cast<uint16_t>(relay->second.relayPort + peer.via->number * 2);
  // Each end's checks carry the receiver's name first.
  relay->second.link->sendControl(
      {{"t", "relay"}, {"lane", peer.via->number}, {"player", ours + ":" + theirs}, {"host", theirs + ":" + ours}});
  const std::string& address = relay->second.relayAddress;
  service_->send({{"t", "signal"}, {"to", peer.client}, {"data", makeCandidate(address, port + PlayerRelay::kPlayerEnd, "0")}});
  peer.link->accept(makeCandidate(address, port + PlayerRelay::kHostEnd, "0"));
}

void DirectHost::release(const Lane& lane) {
  const auto relay = peers_.find(lane.relay);
  if (relay == peers_.end()) return;
  relay->second.laneUsed[lane.number] = false;
  relay->second.link->sendControl({{"t", "relayEnd"}, {"lane", lane.number}});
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

  std::erase_if(reserved_, [&](const auto& r) {
    if (now - r.second.reserved < kConnectTime) return false;
    release(r.second);
    return true;
  });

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

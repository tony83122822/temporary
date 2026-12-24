#include "link.hpp"

namespace gsf::net {
namespace {
// Wraps work so that it is skipped if the owner has gone by the time it runs.
template <typename Events, typename Work>
std::function<void()> guarded(const std::shared_ptr<Events>& events, Work work) {
  return [weak = std::weak_ptr<Events>(events), work = std::move(work)] {
    if (const auto alive = weak.lock()) work(*alive);
  };
}
}  // namespace

ServiceSocket::ServiceSocket(Mailbox& mailbox, const std::string& url, Events events)
    : events_(std::make_shared<Events>(std::move(events))) {
  rtc::WebSocket::Configuration config;
  config.connectionTimeout = std::chrono::seconds(10);
  if (url.starts_with("wss:")) config.caCertificatePemFile = trustedCertificates();
  socket_ = std::make_shared<rtc::WebSocket>(config);
  const std::weak_ptr<Events> weak = events_;
  const auto later = [&mailbox, weak](auto work) {
    if (const auto alive = weak.lock()) mailbox.post(guarded(alive, std::move(work)));
  };
  socket_->onMessage([later](rtc::message_variant data) {
    const auto* text = std::get_if<std::string>(&data);
    if (!text) return;
    Json json = Json::parse(*text, nullptr, false);
    if (!json.is_object()) return;  // includes the "pong" keep-alive reply
    later([json = std::move(json)](Events& e) { e.message(json); });
  });
  socket_->onClosed([later] { later([](Events& e) { e.closed(); }); });
  socket_->open(url);
}

ServiceSocket::~ServiceSocket() {
  events_.reset();
  socket_->resetCallbacks();
  socket_->close();
}

void ServiceSocket::send(const Json& message) {
  if (socket_->isOpen()) socket_->send(message.dump());
}

void ServiceSocket::keepAlive() {
  // The service answers this without waking up, so it costs nothing.
  if (socket_->isOpen()) socket_->send(std::string("ping"));
}

PeerLink::PeerLink(Mailbox& mailbox, const LinkOptions& options, bool offering, Events events)
    : mailbox_(mailbox), events_(std::make_shared<Events>(std::move(events))), localPort_(options.localPort),
      publicPort_(options.publicPort ? options.publicPort : options.localPort), publicAddress_(options.publicAddress) {
  rtc::Configuration config;
  config.iceServers = options.iceServers;
  if (localPort_ != 0) {
    config.enableIceUdpMux = true;
    config.portRangeBegin = config.portRangeEnd = localPort_;
  }
  connection_ = std::make_shared<rtc::PeerConnection>(config);

  connection_->onLocalDescription([this, weak = std::weak_ptr(events_)](rtc::Description d) {
    if (weak.expired()) return;
    const Json signal = {{"type", d.typeString()}, {"sdp", std::string(d)}};
    post([this, signal, mid = d.bundleMid()] {
      events_->signal(signal);
      if (publicAddress_.empty()) return;
      events_->signal(makeCandidate(publicAddress_, publicPort_, mid));
    });
  });
  connection_->onLocalCandidate([this, weak = std::weak_ptr(events_)](rtc::Candidate c) {
    if (weak.expired()) return;
    post([this, c]() mutable {
      events_->signal({{"candidate", c.candidate()}, {"sdpMid", c.mid()}});
      // The router forwards publicPort_ to us, whatever port it shows to the
      // outside for our own traffic, so offer that one too.
      if (localPort_ == 0 || !publicAddress_.empty() || c.type() != rtc::Candidate::Type::ServerReflexive) return;
      if (!c.resolve(rtc::Candidate::ResolveMode::Simple) || !c.address() || c.port() == publicPort_) return;
      c.changeAddress(*c.address(), publicPort_);
      events_->signal({{"candidate", c.candidate()}, {"sdpMid", c.mid()}});
    });
  });
  connection_->onStateChange([this, weak = std::weak_ptr(events_)](rtc::PeerConnection::State s) {
    using State = rtc::PeerConnection::State;
    if (weak.expired()) return;
    if (s == State::Disconnected || s == State::Failed || s == State::Closed) post([this] { finish(); });
  });

  if (offering) {
    rtc::DataChannelInit lossy;
    lossy.reliability.unordered = true;
    lossy.reliability.maxRetransmits = 0;
    adopt(connection_->createDataChannel("reliable"));
    adopt(connection_->createDataChannel("unreliable", lossy));
    if (options.control) adopt(connection_->createDataChannel("control"));
  } else {
    connection_->onDataChannel([this, weak = std::weak_ptr(events_)](std::shared_ptr<rtc::DataChannel> c) {
      if (!weak.expired()) post([this, c] { adopt(c); });
    });
  }
}

PeerLink::~PeerLink() {
  // Stop callbacks first: resetCallbacks waits for any that are running.
  if (reliable_) reliable_->resetCallbacks();
  if (unreliable_) unreliable_->resetCallbacks();
  if (control_) control_->resetCallbacks();
  connection_->resetCallbacks();
  events_.reset();
  connection_->close();
}

void PeerLink::post(std::function<void()> work) {
  mailbox_.post([weak = std::weak_ptr(events_), work = std::move(work)] {
    if (const auto alive = weak.lock()) work();
  });
}

void PeerLink::adopt(std::shared_ptr<rtc::DataChannel> channel) {
  if (channel->label() == "control") {
    if (control_) return;
    control_ = channel;
    channel->onMessage([this](rtc::message_variant data) {
      const auto* text = std::get_if<std::string>(&data);
      if (!text) return;
      Json json = Json::parse(*text, nullptr, false);
      if (!json.is_object()) return;
      post([this, json = std::move(json)] {
        if (events_->control) events_->control(json);
      });
    });
    return;
  }
  const bool isReliable = channel->label() == "reliable";
  auto& slot = isReliable ? reliable_ : unreliable_;
  if (slot) return;
  slot = channel;
  const Channel kind = isReliable ? Channel::Reliable : Channel::Unreliable;
  channel->onOpen([this] { post([this] { channelOpened(); }); });
  channel->onClosed([this] { post([this] { finish(); }); });
  channel->onMessage([this, kind](rtc::message_variant data) {
    if (auto* binary = std::get_if<rtc::binary>(&data)) {
      post([this, kind, bytes = std::move(*binary)] {
        events_->message(kind, {reinterpret_cast<const uint8_t*>(bytes.data()), bytes.size()});
      });
    }
  });
  channelOpened();  // an accepted channel may already be open
}

void PeerLink::channelOpened() {
  if (open_ || finished_ || !reliable_ || !unreliable_ || !reliable_->isOpen() || !unreliable_->isOpen()) return;
  open_ = true;
  events_->opened();
}

void PeerLink::finish() {
  if (finished_) return;
  finished_ = true;
  open_ = false;
  events_->closed();
}

void PeerLink::accept(const Json& signal) {
  try {
    if (signal.contains("sdp")) {
      connection_->setRemoteDescription({signal.at("sdp").get<std::string>(), signal.at("type").get<std::string>()});
    } else if (signal.contains("candidate")) {
      const std::string candidate = signal.at("candidate").get<std::string>();
      if (!candidate.empty()) connection_->addRemoteCandidate({candidate, signal.at("sdpMid").get<std::string>()});
    }
  } catch (const std::exception&) {
    // Malformed or out of order. If it mattered, connecting times out.
  }
}

void PeerLink::send(Channel channel, ByteView message) {
  const auto& c = channel == Channel::Reliable ? reliable_ : unreliable_;
  if (!open_ || !c || !c->isOpen()) return;
  // Position updates are worthless once late, so do not queue them.
  if (channel == Channel::Unreliable && c->bufferedAmount() > 0) return;
  try {
    c->send(reinterpret_cast<const std::byte*>(message.data()), message.size());
  } catch (const std::exception&) {
    // The link closed a moment ago; its closed event is on the way.
  }
}

bool PeerLink::sendControl(const Json& message) {
  if (!open_ || !control_ || !control_->isOpen()) return false;
  try {
    return control_->send(message.dump()), true;
  } catch (const std::exception&) {
    return false;
  }
}

bool PeerLink::goesThrough(const std::string& address, uint16_t port) {
  rtc::Candidate local, remote;
  return connection_->getSelectedCandidatePair(&local, &remote) && remote.address() == address && remote.port() == port;
}

bool PeerLink::isRelayed() {
  rtc::Candidate local, remote;
  return connection_->getSelectedCandidatePair(&local, &remote) &&
         (local.type() == rtc::Candidate::Type::Relayed || remote.type() == rtc::Candidate::Type::Relayed);
}

Json makeCandidate(const std::string& address, uint16_t port, const std::string& mid) {
  return {{"candidate", "candidate:99 1 UDP 1685987071 " + address + " " + std::to_string(port) + " typ srflx raddr 0.0.0.0 rport 0"},
          {"sdpMid", mid}};
}

std::vector<rtc::IceServer> parseIceServers(const Json& list) {
  std::vector<rtc::IceServer> servers;
  for (const Json& entry : list) {
    const Json urls = entry.at("urls").is_array() ? entry.at("urls") : Json::array({entry.at("urls")});
    for (const Json& item : urls) {
      const std::string url = item.get<std::string>();
      const size_t scheme = url.find(':');
      if (scheme == std::string::npos) continue;
      const std::string kind = url.substr(0, scheme);
      std::string address = url.substr(scheme + 1);
      std::string query;
      if (const size_t q = address.find('?'); q != std::string::npos) {
        query = address.substr(q + 1);
        address.resize(q);
      }
      uint16_t port = 3478;
      if (const size_t p = address.rfind(':'); p != std::string::npos) {
        port = static_cast<uint16_t>(std::stoi(address.substr(p + 1)));
        address.resize(p);
      }
      if (port == 53) continue;  // blocked by many networks, and slow to time out
      if (kind == "stun") {
        servers.emplace_back(address, port);
      } else if (kind == "turn" && query != "transport=tcp") {
        // The bundled ICE library supports relays over UDP only.
        servers.emplace_back(address, port, entry.at("username").get<std::string>(),
                             entry.at("credential").get<std::string>(), rtc::IceServer::RelayType::TurnUdp);
      }
    }
  }
  return servers;
}

std::string urlEncode(const std::string& text) {
  constexpr char kHex[] = "0123456789ABCDEF";
  std::string out;
  for (const char ch : text) {
    const auto c = static_cast<unsigned char>(ch);
    if ((c >= '0' && c <= '9') || (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || c == '-' || c == '_') {
      out += ch;
    } else {
      out += {'%', kHex[c >> 4], kHex[c & 15]};
    }
  }
  return out;
}

}  // namespace gsf::net

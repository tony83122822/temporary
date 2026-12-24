#include "direct_client.hpp"

#include <algorithm>

namespace gsf::net {
namespace {
constexpr auto kServiceTime = std::chrono::seconds(12);
constexpr auto kRelayTime = std::chrono::seconds(15);

const char* describe(Refusal why) {
  switch (why) {
    case Refusal::Version: return "the host runs a different version";
    case Refusal::WrongGame: return "the host runs a different game";
    case Refusal::Full: return "the session is full";
    case Refusal::TooFast: return "too many actions were sent";
    case Refusal::Replaced: return "you joined from somewhere else";
    case Refusal::BadMessage: break;
  }
  return "the connection sent something unexpected";
}
}  // namespace

DirectClient::DirectClient(World& world, DirectClientOptions options)
    : options_(std::move(options)), client_(world, options_.playerName, [this](Channel channel, ByteView message) {
        if (link_) link_->send(channel, message);
      }) {
  openService();
}

DirectClient::~DirectClient() {
  service_.reset();
  link_.reset();
}

void DirectClient::openService() {
  retryAt_ = Clock::time_point::max();
  deadline_ = Clock::now() + kServiceTime;
  askedForRelay_ = false;
  status_ = Status::Connecting;
  service_ = std::make_unique<ServiceSocket>(
      mailbox_, options_.service + "/rooms/" + options_.room,
      ServiceSocket::Events{[this](const Json& m) { onService(m); }, [this] { retry(); }});
}

void DirectClient::onService(const Json& m) {
  try {
    const std::string type = m.value("t", "");
    if (type == "welcome") {
      openLink(parseIceServers(m.at("ice")));
      deadline_ = Clock::now() + options_.directTime;
    } else if (type == "signal") {
      if (link_) link_->accept(m.at("data"));
    } else if (type == "relay") {
      if (m.value("ok", false)) {
        openLink(parseIceServers(m.at("ice")));
        deadline_ = Clock::now() + kRelayTime;
      } else {
        relayProblem_ = m.value("why", "relay is unavailable");
        retry();
      }
    }
  } catch (const std::exception&) {
    retry();
  }
}

void DirectClient::openLink(std::vector<rtc::IceServer> iceServers) {
  LinkOptions link;
  link.iceServers = std::move(iceServers);
  PeerLink::Events events;
  events.signal = [this](const Json& data) {
    if (service_) service_->send({{"t", "signal"}, {"data", data}});
  };
  events.opened = [this] {
    status_ = link_->isRelayed() ? Status::Relayed : Status::Direct;
    deadline_ = Clock::time_point::max();
    retryDelay_ = std::chrono::seconds(1);
    relayProblem_.clear();
    service_.reset();  // not needed again unless the link breaks
    client_.connected();
  };
  // Before it opens, a failed link is handled by the deadline. After the host
  // has ended the session, update() reports why.
  events.closed = [this] {
    const bool over = client_.state() == Client::State::Closed || client_.state() == Client::State::Refused;
    if (!over && (status_ == Status::Direct || status_ == Status::Relayed)) retry();
  };
  events.message = [this](Channel channel, ByteView message) { client_.receive(channel, message); };
  link_ = std::make_unique<PeerLink>(mailbox_, link, true, std::move(events));
}

void DirectClient::retry() {
  if (status_ == Status::Ended) return;
  status_ = Status::Connecting;
  client_.disconnected();
  retryAt_ = Clock::now() + retryDelay_;
  deadline_ = Clock::time_point::max();
  retryDelay_ = std::min(retryDelay_ * 2, std::chrono::seconds(20));
}

void DirectClient::update() {
  mailbox_.run();
  if (status_ == Status::Ended) return;
  client_.update();

  if (client_.state() == Client::State::Closed) return end("the host ended the session: " + client_.closeReason());
  if (client_.state() == Client::State::Refused) return end(describe(client_.refusal()));

  const auto now = Clock::now();
  if (status_ != Status::Connecting) {
    lastConnected_ = now;
    return;
  }
  if (now - lastConnected_ > options_.giveUpAfter) {
    return end(relayProblem_.empty()
                   ? "the host could not be reached"
                   : "a direct connection failed (" + relayProblem_ + "); ask the host to open a router port");
  }
  if (now >= retryAt_) {
    link_.reset();
    return openService();
  }
  if (now < deadline_) return;
  if (link_ && !askedForRelay_) {
    askedForRelay_ = true;
    deadline_ = now + kRelayTime;
    if (service_) service_->send({{"t", "relay"}});
  } else {
    retry();
  }
}

void DirectClient::leave() { end("you left"); }

void DirectClient::end(std::string reason) {
  status_ = Status::Ended;
  endReason_ = std::move(reason);
  service_.reset();
  link_.reset();
}

void DirectClient::breakLink() {
  link_.reset();
  retry();
}

}  // namespace gsf::net

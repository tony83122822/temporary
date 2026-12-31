#include "gsf/client.hpp"

#include <algorithm>

namespace gsf {
namespace {
constexpr uint64_t kMaxSnapshot = 64 << 20;
constexpr uint64_t kMaxTickRun = 1'000'000;
constexpr int kChecksBeforeSnapshot = 3;
constexpr uint64_t kSmoothTicks = 4;  // backlog tolerated before speeding up

Writer message(ToHost type) {
  Writer w;
  w.u8(static_cast<uint8_t>(type));
  return w;
}
}  // namespace

Client::Client(World& world, std::string name, Send send)
    : world_(world), name_(std::move(name)), send_(std::move(send)), repairing_(world.regionCount()) {
  if (name_.size() > kMaxName) name_.resize(kMaxName);
}

void Client::connected() {
  if (state_ == State::Closed) return;
  state_ = State::Joining;
  // Anything not yet run is dropped; the host resends it from tick_.
  events_.clear();
  nextCommand_ = 0;
  snapshot_.clear();
  received_ = tick_;
  std::fill(repairing_.begin(), repairing_.end(), false);
  badChecks_ = 0;
  awaitingSnapshot_ = false;
  positionSeq_ = 0;
  positionTick_ = 0;

  Writer w = message(ToHost::Hello);
  w.u8(kProtocolVersion);
  w.u32(world_.typeId());
  w.str(name_);
  w.blob(token_);
  w.u8(hasWorld_ ? 1 : 0);
  w.uint(tick_);
  send_(Channel::Reliable, w.bytes());
}

void Client::disconnected() {
  if (state_ == State::Joining || state_ == State::Playing) state_ = State::Offline;
}

void Client::receive(Channel channel, ByteView bytes) {
  if (state_ != State::Joining && state_ != State::Playing) return;
  Reader r(bytes);
  const auto type = static_cast<ToClient>(r.u8());
  if (channel == Channel::Unreliable) {
    if (type == ToClient::Positions) onPositions(r);
    return;
  }
  switch (type) {
    case ToClient::Welcome: onWelcome(r); break;
    case ToClient::Refused:
      refusal_ = static_cast<Refusal>(r.u8());
      state_ = State::Refused;
      break;
    case ToClient::Snapshot: onSnapshot(r); break;
    case ToClient::Ticks: onTicks(r); break;
    case ToClient::Hashes: {
      Event e{Event::Type::Hashes, received_, {}, {}, 0, {}};
      while (r.remaining() > 0) e.hashes.push_back(r.u32());
      if (!r.done() || e.hashes.size() != world_.regionCount()) return protocolError();
      events_.push_back(std::move(e));
      break;
    }
    case ToClient::Regions: {
      const uint64_t region = r.uint();
      const ByteView data = r.blob();
      if (!r.done() || region >= world_.regionCount()) return protocolError();
      events_.push_back({Event::Type::Region, received_, {}, {}, static_cast<uint32_t>(region),
                         Bytes(data.begin(), data.end())});
      break;
    }
    case ToClient::Roster: onRoster(r); break;
    case ToClient::Closed:
      closeReason_ = r.str(256);
      state_ = State::Closed;
      break;
    default: protocolError(); break;
  }
}

void Client::onWelcome(Reader& r) {
  const uint64_t player = r.uint();
  const ByteView token = r.raw(sizeof(SessionToken));
  const uint64_t rate = r.uint();
  const uint64_t lastSeq = r.uint();
  const bool replay = r.u8() != 0;
  if (!r.done() || player == 0 || player > UINT32_MAX || rate == 0 || rate > 1000) return protocolError();
  const bool firstJoin = token_.empty();
  const bool sameSession = std::equal(token.begin(), token.end(), token_.begin(), token_.end());
  token_.assign(token.begin(), token.end());
  playerId_ = static_cast<PlayerId>(player);
  ticksPerSecond_ = static_cast<uint32_t>(rate);
  state_ = State::Playing;
  if (replay) ++stats_.replays;

  // A new session means the host forgot us, so old commands no longer apply.
  if (!sameSession && !firstJoin) {
    unconfirmed_.clear();
    seq_ = 0;
  }
  while (!unconfirmed_.empty() && unconfirmed_.front().first <= lastSeq) unconfirmed_.pop_front();
  seq_ = std::max(seq_, lastSeq);
  for (const auto& [seq, data] : unconfirmed_) sendCommand(seq, data);
}

void Client::onSnapshot(Reader& r) {
  const uint64_t tick = r.uint();
  const uint64_t total = r.uint();
  const uint64_t offset = r.uint();
  const ByteView data = r.raw(r.remaining());
  if (!r.done() || total > kMaxSnapshot || offset != snapshot_.size() || data.size() > total - offset) {
    return protocolError();
  }
  snapshot_.insert(snapshot_.end(), data.begin(), data.end());
  if (snapshot_.size() < total) return;
  events_.push_back({Event::Type::Snapshot, tick, {}, {}, 0, std::move(snapshot_)});
  snapshot_.clear();
  received_ = tick;
}

void Client::onTicks(Reader& r) {
  const uint64_t from = r.uint();
  const uint64_t to = r.uint();
  if (!r.ok() || from != received_ || to < from || to - from > kMaxTickRun) return protocolError();
  Event e{Event::Type::Ticks, to, {}, {}, 0, {}};
  uint64_t last = from;
  while (r.remaining() > 0) {
    const uint64_t tick = from + r.uint();
    const uint64_t player = r.uint();
    const uint64_t seq = r.uint();
    const ByteView data = r.blob();
    if (!r.ok() || tick <= from || tick < last || tick > to || player > UINT32_MAX) return protocolError();
    last = tick;
    if (player == playerId_) {
      while (!unconfirmed_.empty() && unconfirmed_.front().first <= seq) unconfirmed_.pop_front();
    }
    e.commands.push_back({tick, static_cast<PlayerId>(player), Bytes(data.begin(), data.end())});
  }
  received_ = to;
  events_.push_back(std::move(e));
}

void Client::onRoster(Reader& r) {
  const uint64_t count = r.uint();
  std::vector<PlayerInfo> list;
  for (uint64_t i = 0; i < count && r.ok(); ++i) {
    PlayerInfo p;
    p.id = static_cast<PlayerId>(r.uint());
    p.name = r.str(kMaxName);
    p.connected = r.u8() != 0;
    list.push_back(std::move(p));
  }
  if (!r.done()) return protocolError();
  players_ = std::move(list);
}

void Client::onPositions(Reader& r) {
  const uint64_t tick = r.uint();
  if (!r.ok() || tick <= positionTick_) return;  // older than what we have
  std::map<PlayerId, Track> next;
  while (r.remaining() > 0) {
    const auto id = static_cast<PlayerId>(r.uint());
    const PlayerPosition p = readPosition(r);
    const auto old = tracks_.find(id);
    next[id] = {old == tracks_.end() ? p : old->second.to, p};
  }
  if (!r.done()) return;
  positionTick_ = tick;
  tracks_ = std::move(next);
}

void Client::submit(ByteView command) {
  if (state_ == State::Closed || state_ == State::Refused) return;
  unconfirmed_.emplace_back(++seq_, Bytes(command.begin(), command.end()));
  // While offline or joining, commands wait and are sent after Welcome.
  if (state_ == State::Playing) sendCommand(seq_, unconfirmed_.back().second);
}

void Client::sendCommand(uint64_t seq, const Bytes& data) {
  Writer w = message(ToHost::Command);
  w.uint(seq);
  w.blob(data);
  send_(Channel::Reliable, w.bytes());
}

void Client::setPosition(const PlayerPosition& position) {
  if (state_ != State::Playing) return;
  Writer w = message(ToHost::Position);
  w.uint(++positionSeq_);
  writePosition(w, position);
  send_(Channel::Unreliable, w.bytes());
}

void Client::update() {
  const uint64_t behind = backlog();
  advance(behind > kSmoothTicks ? 1 + (behind - kSmoothTicks + 3) / 4 : 1);
}

uint64_t Client::advance(uint64_t maxTicks) {
  uint64_t ran = 0;
  while (!events_.empty()) {
    Event& e = events_.front();
    if (e.type == Event::Type::Ticks) {
      while (tick_ < e.tick) {
        if (ran == maxTicks) return ran;
        ++tick_;
        ++ran;
        for (; nextCommand_ < e.commands.size() && e.commands[nextCommand_].tick == tick_; ++nextCommand_) {
          world_.apply(e.commands[nextCommand_].player, e.commands[nextCommand_].data);
        }
        world_.step(tick_);
      }
      nextCommand_ = 0;
    } else if (e.type == Event::Type::Snapshot) {
      applySnapshot(e);
    } else if (hasWorld_ && e.type == Event::Type::Hashes) {
      checkHashes(e);
    } else if (hasWorld_ && e.type == Event::Type::Region) {
      Reader r(e.data);
      repairing_[e.region] = false;
      if (world_.readRegion(e.region, r) && r.done()) ++stats_.repairedRegions;
    }
    if (events_.empty()) break;  // cleared by a protocol error
    events_.pop_front();
  }
  return ran;
}

void Client::applySnapshot(const Event& e) {
  Reader r(e.data);
  for (uint32_t i = 0; i < world_.regionCount(); ++i) {
    if (!world_.readRegion(i, r)) {
      hasWorld_ = false;
      return protocolError();
    }
  }
  tick_ = e.tick;
  hasWorld_ = true;
  awaitingSnapshot_ = false;
  badChecks_ = 0;
  std::fill(repairing_.begin(), repairing_.end(), false);
  ++stats_.snapshots;
}

void Client::checkHashes(const Event& e) {
  if (awaitingSnapshot_) return;
  std::vector<uint32_t> wrong;
  bool any = false;
  for (uint32_t i = 0; i < world_.regionCount(); ++i) {
    if (world_.hashRegion(i) == e.hashes[i]) continue;
    any = true;
    if (repairing_[i]) continue;  // already on its way
    wrong.push_back(i);
    repairing_[i] = true;
  }
  badChecks_ = any ? badChecks_ + 1 : 0;
  stats_.desyncedRegions += wrong.size();
  if (badChecks_ > kChecksBeforeSnapshot) return requestSnapshot();
  if (wrong.empty()) return;
  Writer w = message(ToHost::RegionRequest);
  w.uint(wrong.size());
  for (const uint32_t region : wrong) w.uint(region);
  send_(Channel::Reliable, w.bytes());
}

// Repairs keep failing, so the difference is spreading faster than it is
// being fixed. Replace the whole world.
void Client::requestSnapshot() {
  awaitingSnapshot_ = true;
  send_(Channel::Reliable, message(ToHost::SnapshotRequest).bytes());
}

void Client::protocolError() {
  refusal_ = Refusal::BadMessage;
  state_ = State::Refused;
  events_.clear();
}

PlayerPosition Client::position(PlayerId player, int blend) const {
  const auto it = tracks_.find(player);
  if (it == tracks_.end()) return {};
  const auto& [from, to] = it->second;
  const auto mix = [blend](int32_t a, int32_t b) {
    return static_cast<int32_t>(a + (static_cast<int64_t>(b) - a) * blend / 256);
  };
  return {mix(from.x, to.x), mix(from.y, to.y), to.status};
}

}  // namespace gsf

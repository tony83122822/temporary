#include "gsf/host.hpp"

#include <algorithm>

namespace gsf {
namespace {
constexpr uint32_t kSaveMagic = 0x31465347;  // "GSF1"

Writer message(ToClient type) {
  Writer w;
  w.u8(static_cast<uint8_t>(type));
  return w;
}
}  // namespace

Host::Host(World& world, HostConfig config, std::string hostName, Send send, Drop drop, MakeToken makeToken)
    : world_(world), config_(config), send_(std::move(send)), drop_(std::move(drop)),
      makeToken_(std::move(makeToken)) {
  Session& s = sessions_[kHostPlayer];
  s.name = std::move(hostName);
  s.token = makeToken_();
}

void Host::connected(ConnectionId connection) { connections_[connection] = 0; }

void Host::disconnected(ConnectionId connection) {
  const auto it = connections_.find(connection);
  if (it == connections_.end()) return;
  const PlayerId player = it->second;
  connections_.erase(it);
  if (player == 0) return;
  Session& s = sessions_.at(player);
  s.connection = 0;
  s.offlineSince = tick_;
  sendRoster();
}

void Host::receive(ConnectionId connection, Channel channel, ByteView message) {
  const auto it = connections_.find(connection);
  if (it == connections_.end() || closed_) return;
  Reader r(message);
  const auto type = static_cast<ToHost>(r.u8());

  if (it->second == 0) {
    // An early unreliable packet can overtake Hello; it is safe to ignore.
    if (channel == Channel::Unreliable) return;
    if (type == ToHost::Hello) onHello(connection, r);
    else refuse(connection, Refusal::BadMessage);
    return;
  }

  Session& s = sessions_.at(it->second);
  if (channel == Channel::Unreliable) {
    if (type != ToHost::Position) return;
    const uint64_t seq = r.uint();
    const PlayerPosition p = readPosition(r);
    if (r.done() && seq > s.positionSeq) {
      s.positionSeq = seq;
      s.position = p;
    }
    return;
  }
  switch (type) {
    case ToHost::Command: onCommand(it->second, s, r); break;
    case ToHost::RegionRequest: onRegionRequest(s, r); break;
    case ToHost::SnapshotRequest:
      flush();
      sendSnapshot(connection);
      break;
    default: refuse(connection, Refusal::BadMessage); break;
  }
}

void Host::onHello(ConnectionId connection, Reader& r) {
  const uint8_t version = r.u8();
  if (r.ok() && version != kProtocolVersion) return refuse(connection, Refusal::Version);
  const uint32_t game = r.u32();
  std::string name = r.str(kMaxName);
  const ByteView token = r.blob(sizeof(SessionToken));
  const bool hasWorld = r.u8() != 0;
  const uint64_t lastTick = r.uint();
  if (!r.done()) return refuse(connection, Refusal::BadMessage);
  if (game != world_.typeId()) return refuse(connection, Refusal::WrongGame);

  PlayerId player = 0;
  if (token.size() == sizeof(SessionToken)) {
    for (const auto& [id, s] : sessions_) {
      if (id != kHostPlayer && std::equal(token.begin(), token.end(), s.token.begin())) player = id;
    }
  }
  const bool resuming = player != 0;
  if (resuming && sessions_.at(player).connection != 0) {
    // The old link has not timed out yet. The newest one wins.
    const ConnectionId old = sessions_.at(player).connection;
    refuse(old, Refusal::Replaced);
  }
  if (onlineCount() >= config_.maxPlayers) return refuse(connection, Refusal::Full);
  if (!resuming) {
    player = nextPlayer_++;
    sessions_[player].token = makeToken_();
  }

  flush();  // everyone is now level at tick_, and so is the new client below
  Session& s = sessions_.at(player);
  s.name = std::move(name);
  s.connection = connection;
  s.positionSeq = 0;
  s.commandCredit = static_cast<uint64_t>(config_.commandBurst) * config_.ticksPerSecond;
  connections_[connection] = player;

  const bool replay = resuming && hasWorld && lastTick >= logStart_ && lastTick <= tick_;
  Writer w = message(ToClient::Welcome);
  w.uint(player);
  w.raw(s.token);
  w.uint(config_.ticksPerSecond);
  w.uint(s.lastSeq);
  w.u8(replay ? 1 : 0);
  send(connection, Channel::Reliable, w);
  if (replay) {
    ++stats_.replays;
    sendTicks(connection, lastTick);
  } else {
    sendSnapshot(connection);
  }
  sendRoster();
}

void Host::onCommand(PlayerId player, Session& s, Reader& r) {
  const uint64_t seq = r.uint();
  const ByteView data = r.blob(config_.maxCommandSize);
  if (!r.done()) return refuse(s.connection, Refusal::BadMessage);
  if (seq <= s.lastSeq) return;  // resent after a reconnect, already accepted
  if (s.commandCredit < config_.ticksPerSecond) return refuse(s.connection, Refusal::TooFast);
  s.commandCredit -= config_.ticksPerSecond;
  s.lastSeq = seq;
  queued_.push_back({0, player, seq, Bytes(data.begin(), data.end())});
}

void Host::onRegionRequest(const Session& s, Reader& r) {
  const uint64_t count = r.uint();
  if (!r.ok() || count > world_.regionCount()) return refuse(s.connection, Refusal::BadMessage);
  std::vector<uint32_t> regions;
  for (uint64_t i = 0; i < count; ++i) {
    const uint64_t region = r.uint();
    if (!r.ok() || region >= world_.regionCount()) return refuse(s.connection, Refusal::BadMessage);
    regions.push_back(static_cast<uint32_t>(region));
  }
  // Bring the client level first, so the regions match the tick it is on
  // when it reads them.
  flush();
  for (const uint32_t region : regions) {
    Writer data;
    world_.writeRegion(region, data);
    Writer w = message(ToClient::Regions);
    w.uint(region);
    w.blob(data.bytes());
    send(s.connection, Channel::Reliable, w);
    ++stats_.regionsRepaired;
  }
}

void Host::submit(ByteView command) {
  if (command.size() > config_.maxCommandSize || closed_) return;
  queued_.push_back({0, kHostPlayer, ++hostSeq_, Bytes(command.begin(), command.end())});
}

void Host::step() {
  if (closed_) return;
  ++tick_;
  // A flood of commands is spread over several ticks, so that one tick always
  // fits in one message.
  size_t bytes = 0;
  while (!queued_.empty() && bytes < config_.messageSize) {
    LoggedCommand& c = queued_.front();
    c.tick = tick_;
    bytes += c.data.size() + 16;
    world_.apply(c.player, c.data);
    log_.push_back(std::move(c));
    queued_.pop_front();
  }
  world_.step(tick_);

  const uint64_t maxCredit = static_cast<uint64_t>(config_.commandBurst) * config_.ticksPerSecond;
  for (auto it = sessions_.begin(); it != sessions_.end();) {
    Session& s = it->second;
    s.commandCredit = std::min(maxCredit, s.commandCredit + config_.commandsPerSecond);
    const bool expired = it->first != kHostPlayer && s.connection == 0 &&
                         tick_ - s.offlineSince > config_.logTicks;
    it = expired ? sessions_.erase(it) : std::next(it);
  }

  const bool hashDue = tick_ % config_.ticksPerHash == 0;
  if (hashDue || tick_ - flushed_ >= config_.ticksPerFlush) flush();
  if (hashDue && onlineCount() > 1) {
    Writer w = message(ToClient::Hashes);
    for (uint32_t i = 0; i < world_.regionCount(); ++i) w.u32(world_.hashRegion(i));
    broadcast(Channel::Reliable, w);
  }
  if (tick_ > config_.logTicks) {
    logStart_ = std::max(logStart_, tick_ - config_.logTicks);
    while (!log_.empty() && log_.front().tick <= logStart_) log_.pop_front();
  }
  sendPositions();
}

void Host::flush() {
  if (flushed_ == tick_) return;
  const uint64_t from = flushed_;
  flushed_ = tick_;
  for (const auto& [id, s] : sessions_) {
    if (s.connection != 0) sendTicks(s.connection, from);
  }
}

// Ticks message: [from][to] then for each command [ticks after from][player][seq][data].
// A long replay is split, always between ticks, to keep messages small.
void Host::sendTicks(ConnectionId connection, uint64_t from) {
  auto it = std::upper_bound(log_.begin(), log_.end(), from,
                             [](uint64_t t, const LoggedCommand& c) { return t < c.tick; });
  do {
    Writer commands;
    uint64_t to = tick_;
    while (it != log_.end()) {
      commands.uint(it->tick - from);
      commands.uint(it->player);
      commands.uint(it->seq);
      commands.blob(it->data);
      const uint64_t done = it->tick;
      ++it;
      if (commands.size() >= config_.messageSize && it != log_.end() && it->tick != done) {
        to = done;
        break;
      }
    }
    Writer w = message(ToClient::Ticks);
    w.uint(from);
    w.uint(to);
    w.raw(commands.bytes());
    send(connection, Channel::Reliable, w);
    from = to;
  } while (from < tick_);
}

// Sent in pieces, because WebRTC limits how large one message can be.
void Host::sendSnapshot(ConnectionId connection) {
  ++stats_.snapshots;
  Writer all;
  for (uint32_t i = 0; i < world_.regionCount(); ++i) world_.writeRegion(i, all);
  const ByteView data = all.bytes();
  size_t offset = 0;
  do {
    const size_t n = std::min<size_t>(config_.messageSize, data.size() - offset);
    Writer w = message(ToClient::Snapshot);
    w.uint(tick_);
    w.uint(data.size());
    w.uint(offset);
    w.raw(data.subspan(offset, n));
    send(connection, Channel::Reliable, w);
    offset += n;
  } while (offset < data.size());
}

void Host::sendRoster() {
  Writer w = message(ToClient::Roster);
  const auto list = players();
  w.uint(list.size());
  for (const PlayerInfo& p : list) {
    w.uint(p.id);
    w.str(p.name);
    w.u8(p.connected ? 1 : 0);
  }
  broadcast(Channel::Reliable, w);
}

void Host::sendPositions() {
  if (onlineCount() < 2) return;
  for (const auto& [to, target] : sessions_) {
    if (target.connection == 0) continue;
    Writer w = message(ToClient::Positions);
    w.uint(tick_);
    for (const auto& [id, s] : sessions_) {
      if (id == to || (id != kHostPlayer && s.connection == 0)) continue;
      w.uint(id);
      writePosition(w, s.position);
    }
    send(target.connection, Channel::Unreliable, w);
  }
}

void Host::close(std::string_view reason) {
  if (closed_) return;
  flush();
  Writer w = message(ToClient::Closed);
  w.str(reason);
  broadcast(Channel::Reliable, w);
  closed_ = true;
}

void Host::refuse(ConnectionId connection, Refusal why) {
  Writer w = message(ToClient::Refused);
  w.u8(static_cast<uint8_t>(why));
  send(connection, Channel::Reliable, w);
  disconnected(connection);
  drop_(connection);
}

void Host::send(ConnectionId connection, Channel channel, const Writer& w) {
  (channel == Channel::Reliable ? stats_.reliableBytes : stats_.unreliableBytes) += w.size();
  send_(connection, channel, w.bytes());
}

void Host::broadcast(Channel channel, const Writer& w) {
  for (const auto& [id, s] : sessions_) {
    if (s.connection != 0) send(s.connection, channel, w);
  }
}

uint32_t Host::onlineCount() const {
  uint32_t n = 0;
  for (const auto& [id, s] : sessions_) n += id == kHostPlayer || s.connection != 0;
  return n;
}

std::vector<PlayerInfo> Host::players() const {
  std::vector<PlayerInfo> list;
  for (const auto& [id, s] : sessions_) list.push_back({id, s.name, id == kHostPlayer || s.connection != 0});
  return list;
}

std::optional<PlayerPosition> Host::position(PlayerId player) const {
  const auto it = sessions_.find(player);
  if (it == sessions_.end()) return std::nullopt;
  return it->second.position;
}

Bytes Host::save() const {
  Writer w;
  w.u32(kSaveMagic);
  w.u32(world_.typeId());
  w.uint(tick_);
  w.uint(nextPlayer_);
  w.uint(world_.regionCount());
  for (uint32_t i = 0; i < world_.regionCount(); ++i) world_.writeRegion(i, w);
  return w.take();
}

bool Host::load(ByteView save) {
  Reader r(save);
  if (r.u32() != kSaveMagic || r.u32() != world_.typeId()) return false;
  const uint64_t tick = r.uint();
  const uint64_t nextPlayer = r.uint();
  if (r.uint() != world_.regionCount() || nextPlayer > UINT32_MAX) return false;
  for (uint32_t i = 0; i < world_.regionCount(); ++i) {
    if (!world_.readRegion(i, r)) return false;
  }
  if (!r.done()) return false;
  tick_ = flushed_ = logStart_ = tick;
  nextPlayer_ = std::max(nextPlayer_, static_cast<PlayerId>(nextPlayer));
  return true;
}

}  // namespace gsf

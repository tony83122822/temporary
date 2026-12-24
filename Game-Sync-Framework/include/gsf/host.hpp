// The authoritative side of a player-hosted session.
#pragma once
#include <deque>
#include <functional>
#include <map>
#include <optional>
#include <string>

#include "gsf/protocol.hpp"

namespace gsf {

using ConnectionId = uint64_t;

struct HostConfig {
  uint32_t ticksPerSecond = 20;
  uint32_t ticksPerFlush = 2;     // commands are batched into one message
  uint32_t ticksPerHash = 40;     // desync check interval
  uint32_t logTicks = 20 * 300;   // how far back a reconnect can be replayed
  uint32_t maxPlayers = 5;        // including the host's own player
  uint32_t messageSize = 16000;      // larger data is split; every browser accepts this
  uint32_t maxCommandSize = 1024;
  uint32_t commandsPerSecond = 100;  // sustained, per client
  uint32_t commandBurst = 400;
};

struct HostStats {
  uint64_t reliableBytes = 0;
  uint64_t unreliableBytes = 0;
  uint64_t snapshots = 0;
  uint64_t replays = 0;
  uint64_t regionsRepaired = 0;
};

// Host knows nothing about sockets or clocks. The owner reports connection
// events, calls step() once per tick, and delivers what `send` is given.
// All calls must come from one thread.
class Host {
 public:
  using Send = std::function<void(ConnectionId, Channel, ByteView)>;
  using Drop = std::function<void(ConnectionId)>;       // close the link after sending
  using MakeToken = std::function<SessionToken()>;      // must be unpredictable

  Host(World& world, HostConfig config, std::string hostName, Send send, Drop drop, MakeToken makeToken);

  void connected(ConnectionId connection);
  void disconnected(ConnectionId connection);
  void receive(ConnectionId connection, Channel channel, ByteView message);

  // Actions of the host's own player, who has id 1.
  void submit(ByteView command);
  void setPosition(const PlayerPosition& position) { sessions_.at(kHostPlayer).position = position; }

  void step();
  // Tells every client that the session is over.
  void close(std::string_view reason);

  Bytes save() const;
  // Restores a save into a new host before anyone connects.
  bool load(ByteView save);

  uint64_t tick() const { return tick_; }
  const HostStats& stats() const { return stats_; }
  std::vector<PlayerInfo> players() const;
  std::optional<PlayerPosition> position(PlayerId player) const;

  static constexpr PlayerId kHostPlayer = 1;

 private:
  struct Session {
    std::string name;
    SessionToken token{};
    ConnectionId connection = 0;  // 0 while offline
    uint64_t lastSeq = 0;         // last command accepted
    uint64_t offlineSince = 0;
    uint64_t commandCredit = 0;   // in 1/ticksPerSecond of a command
    uint64_t positionSeq = 0;
    PlayerPosition position;
  };
  struct LoggedCommand {
    uint64_t tick;
    PlayerId player;
    uint64_t seq;
    Bytes data;
  };

  void onHello(ConnectionId connection, Reader& r);
  void onCommand(PlayerId player, Session& s, Reader& r);
  void onRegionRequest(const Session& s, Reader& r);
  void sendSnapshot(ConnectionId connection);
  void sendTicks(ConnectionId connection, uint64_t from);
  void sendRoster();
  void sendPositions();
  void flush();
  void refuse(ConnectionId connection, Refusal why);
  void send(ConnectionId connection, Channel channel, const Writer& w);
  void broadcast(Channel channel, const Writer& w);
  uint32_t onlineCount() const;

  World& world_;
  HostConfig config_;
  Send send_;
  Drop drop_;
  MakeToken makeToken_;

  uint64_t tick_ = 0;
  uint64_t flushed_ = 0;   // clients have been told about ticks up to here
  uint64_t logStart_ = 0;  // replay is possible from this tick onwards
  std::deque<LoggedCommand> log_;
  std::deque<LoggedCommand> queued_;
  std::map<PlayerId, Session> sessions_;
  std::map<ConnectionId, PlayerId> connections_;  // 0 until Hello arrives
  PlayerId nextPlayer_ = kHostPlayer + 1;
  uint64_t hostSeq_ = 0;
  bool closed_ = false;
  HostStats stats_;
};

}  // namespace gsf

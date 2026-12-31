// The joining side of a player-hosted session.
#pragma once
#include <deque>
#include <functional>
#include <map>
#include <string>

#include "gsf/protocol.hpp"

namespace gsf {

struct ClientStats {
  uint64_t snapshots = 0;
  uint64_t replays = 0;
  uint64_t desyncedRegions = 0;
  uint64_t repairedRegions = 0;
};

// Client runs its own copy of the World, but only as far as the host has
// confirmed, so both apply the same commands on the same tick.
// Like Host, it knows nothing about sockets or clocks.
class Client {
 public:
  using Send = std::function<void(Channel, ByteView)>;
  enum class State { Offline, Joining, Playing, Refused, Closed };

  Client(World& world, std::string name, Send send);

  void connected();     // call each time a link to the host opens
  void disconnected();  // progress is kept, so the next link can catch up
  void receive(Channel channel, ByteView message);

  void submit(ByteView command);
  void setPosition(const PlayerPosition& position);

  // Call once per tick. Runs one tick normally, and more while catching up.
  void update();
  // Runs at most maxTicks confirmed ticks and returns how many ran.
  uint64_t advance(uint64_t maxTicks);

  State state() const { return state_; }
  Refusal refusal() const { return refusal_; }
  const std::string& closeReason() const { return closeReason_; }
  PlayerId playerId() const { return playerId_; }
  uint32_t ticksPerSecond() const { return ticksPerSecond_; }
  uint64_t tick() const { return tick_; }
  uint64_t backlog() const { return received_ > tick_ ? received_ - tick_ : 0; }
  size_t unconfirmedCommands() const { return unconfirmed_.size(); }
  const ClientStats& stats() const { return stats_; }
  const std::vector<PlayerInfo>& players() const { return players_; }

  // Another player's position, blended between the last two updates.
  // blend is 0..256, where 256 is the newest known position.
  PlayerPosition position(PlayerId player, int blend = 256) const;

 private:
  struct Command {
    uint64_t tick;
    PlayerId player;
    Bytes data;
  };
  // Things to do in order. `tick` is the tick the world must have reached.
  struct Event {
    enum class Type { Ticks, Hashes, Region, Snapshot } type;
    uint64_t tick = 0;
    std::vector<Command> commands;
    std::vector<uint32_t> hashes;
    uint32_t region = 0;
    Bytes data;
  };
  struct Track {
    PlayerPosition from, to;
  };

  void onWelcome(Reader& r);
  void onSnapshot(Reader& r);
  void onTicks(Reader& r);
  void onRoster(Reader& r);
  void onPositions(Reader& r);
  void checkHashes(const Event& e);
  void applySnapshot(const Event& e);
  void sendCommand(uint64_t seq, const Bytes& data);
  void requestSnapshot();
  void protocolError();

  World& world_;
  std::string name_;
  Send send_;
  State state_ = State::Offline;
  Refusal refusal_{};
  std::string closeReason_;

  Bytes token_;
  PlayerId playerId_ = 0;
  uint32_t ticksPerSecond_ = 20;
  bool hasWorld_ = false;
  uint64_t tick_ = 0;
  uint64_t received_ = 0;  // host's confirmed tick, once the queue is run
  std::deque<Event> events_;
  size_t nextCommand_ = 0;  // within the front Ticks event
  Bytes snapshot_;          // chunks received so far
  std::vector<bool> repairing_;
  int badChecks_ = 0;  // desync checks failed in a row
  bool awaitingSnapshot_ = false;

  uint64_t seq_ = 0;
  std::deque<std::pair<uint64_t, Bytes>> unconfirmed_;
  uint64_t positionSeq_ = 0;
  uint64_t positionTick_ = 0;
  std::map<PlayerId, Track> tracks_;
  std::vector<PlayerInfo> players_;
  ClientStats stats_;
};

}  // namespace gsf

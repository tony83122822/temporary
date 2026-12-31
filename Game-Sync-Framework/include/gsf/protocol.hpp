// Messages exchanged between the host and its clients.
#pragma once
#include <array>
#include <cstdint>
#include <string>

#include "gsf/world.hpp"

namespace gsf {

inline constexpr uint8_t kProtocolVersion = 1;
inline constexpr size_t kMaxName = 32;

// Reliable messages arrive once and in order. Unreliable ones may be lost,
// repeated or reordered, and are used only for data the next one replaces.
enum class Channel : uint8_t { Reliable = 0, Unreliable = 1 };

enum class ToHost : uint8_t { Hello = 1, Command, RegionRequest, SnapshotRequest, Position };
enum class ToClient : uint8_t {
  Welcome = 1, Refused, Snapshot, Ticks, Hashes, Regions, Roster, Closed, Positions
};

enum class Refusal : uint8_t { Version = 1, WrongGame, Full, BadMessage, TooFast, Replaced };

using SessionToken = std::array<uint8_t, 16>;

struct PlayerPosition {
  int32_t x = 0;  // fixed point, 256 units per tile
  int32_t y = 0;
  uint32_t status = 0;  // meaning chosen by the game, e.g. health or activity
};

struct PlayerInfo {
  PlayerId id = 0;
  std::string name;
  bool connected = false;
};

inline void writePosition(Writer& w, const PlayerPosition& p) {
  w.sint(p.x);
  w.sint(p.y);
  w.uint(p.status);
}

inline PlayerPosition readPosition(Reader& r) {
  const int64_t x = r.sint();
  const int64_t y = r.sint();
  const uint64_t status = r.uint();
  if (x < INT32_MIN || x > INT32_MAX || y < INT32_MIN || y > INT32_MAX || status > UINT32_MAX) r.fail();
  return {static_cast<int32_t>(x), static_cast<int32_t>(y), static_cast<uint32_t>(status)};
}

}  // namespace gsf

// The interface a turn-based game implements to run in cloud-hosted mode.
#pragma once
#include <string>
#include <string_view>

#include "gsf/bytes.hpp"

namespace gsf {

// Actions and views are short UTF-8 text, so they are easy to read in logs
// and in a browser. The same rules as World apply: integers only, no clocks,
// and no randomness except from the seed.
class TurnGame {
 public:
  virtual ~TurnGame() = default;

  virtual uint32_t minPlayers() const = 0;
  virtual uint32_t maxPlayers() const = 0;

  // The seed comes from a secure random source on the server and is secret.
  virtual bool start(uint32_t players, ByteView seed) = 0;
  // Returns false, changing nothing, if the action is not allowed now.
  virtual bool act(uint32_t seat, std::string_view action) = 0;
  virtual bool finished() const = 0;

  // Everything needed to continue later. This contains hidden information
  // and must never be sent to a player.
  virtual void writeState(Writer& out) const = 0;
  virtual bool readState(ByteView in) = 0;

  // What one seat is allowed to see, as JSON.
  virtual std::string view(uint32_t seat) const = 0;
};

}  // namespace gsf

// The interface a real-time game implements to be synchronised.
#pragma once
#include "gsf/bytes.hpp"

namespace gsf {

using PlayerId = uint32_t;

// Rules for an implementation. The host and every client run the same World,
// so given the same state and the same calls it must produce the same result
// on Windows, Linux and WebAssembly:
//   - use integers or fixed-point numbers, never floating point
//   - never read clocks, random devices, pointers or unordered containers
//   - ignore an invalid command in the same way everywhere
//   - write every piece of state that affects step() in writeRegion(), because
//     that is what desync checks compare and repairs resend
class World {
 public:
  virtual ~World() = default;

  // Identifies the game and its rules version. Peers with different values
  // cannot play together.
  virtual uint32_t typeId() const = 0;

  virtual void apply(PlayerId player, ByteView command) = 0;
  // Advances the simulation by one tick.
  virtual void step(uint64_t tick) = 0;

  virtual uint32_t regionCount() const = 0;
  virtual void writeRegion(uint32_t region, Writer& out) const = 0;
  // Replaces a region. Returns false, leaving the region unchanged, if the
  // data is malformed.
  virtual bool readRegion(uint32_t region, Reader& in) = 0;

  uint32_t hashRegion(uint32_t region) const {
    Writer w;
    writeRegion(region, w);
    return hashBytes(w.bytes());
  }
};

}  // namespace gsf

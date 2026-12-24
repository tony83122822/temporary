// Lets one player pass packets between the host and a player who cannot reach
// the host. The packets stay encrypted end to end: the relaying player can
// neither read nor change them.
#pragma once
#include <array>
#include <atomic>
#include <cstdint>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

namespace gsf::net {

// Each lane has two UDP ports, one for each end. Both ends send to their port
// here, so it works whatever routers they are behind. A lane never sends to an
// address that has not first proved that it belongs to the session, so it
// cannot be used to reach anything else.
class PlayerRelay {
 public:
  // Uses the ports from firstPort to firstPort + lanes * 2 - 1.
  PlayerRelay(uint16_t firstPort, size_t lanes);
  ~PlayerRelay();

  // Every port was free.
  bool ok() const { return ok_; }
  size_t lanes() const { return lanes_.size(); }

  // The names are the ICE user names that each end puts in its connection
  // checks. Ends whatever used the lane before.
  void open(size_t lane, std::string playerName, std::string hostName);
  void close(size_t lane);

  static constexpr size_t kPlayerEnd = 0, kHostEnd = 1;

 private:
  struct End {
    uintptr_t socket = 0;
    bool bound = false;
    std::string name;    // empty = closed
    uint32_t address = 0;  // both in network order; 0 until proved
    uint16_t port = 0;
  };
  using Lane = std::array<End, 2>;

  void run();
  static bool isCheckFrom(const std::string& name, const uint8_t* data, size_t size);

  std::vector<Lane> lanes_;
  bool ok_ = true;
  std::mutex mutex_;
  std::atomic<bool> stopping_ = false;
  std::thread thread_;
};

}  // namespace gsf::net

// Asks the home router, over UPnP, to pass UDP ports to this computer.
#pragma once
#include <condition_variable>
#include <cstdint>
#include <functional>
#include <mutex>
#include <string>
#include <thread>

namespace gsf::net {

// Works on its own thread, because routers can take seconds to answer. The
// ports are renewed while this object exists and closed when it is destroyed.
class RouterPorts {
 public:
  struct Result {
    bool open = false;
    std::string address;  // the router's address on the internet
    std::string problem;  // why they are not open, in words suitable for the player
  };
  // Opens `count` ports from `first`, with the same numbers on the router.
  // `done` is called once, on the other thread.
  RouterPorts(uint16_t first, uint16_t count, std::function<void(const Result&)> done);
  ~RouterPorts();

  // A random start for a block of ports, below the range that systems hand
  // out by themselves or reserve.
  static uint16_t pick();

 private:
  void run(uint16_t first, uint16_t count);
  bool waitFor(std::chrono::seconds time);  // false when stopping

  std::function<void(const Result&)> done_;
  std::mutex mutex_;
  std::condition_variable wake_;
  bool stopping_ = false;
  std::thread thread_;
};

}  // namespace gsf::net

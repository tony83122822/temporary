// Asks the home router, over UPnP, to pass a UDP port to this computer.
#pragma once
#include <condition_variable>
#include <cstdint>
#include <functional>
#include <mutex>
#include <string>
#include <thread>

namespace gsf::net {

// Works on its own thread, because routers can take seconds to answer. The
// port is renewed while this object exists and closed when it is destroyed.
class RouterPort {
 public:
  struct Result {
    bool open = false;
    std::string address;  // the router's address on the internet
    uint16_t port = 0;
    std::string problem;  // why it is not open, in words suitable for the player
  };
  // `done` is called on the other thread, once for each change.
  RouterPort(uint16_t localPort, std::function<void(const Result&)> done);
  ~RouterPort();

 private:
  void run(uint16_t localPort);
  bool waitFor(std::chrono::seconds time);  // false when stopping

  std::function<void(const Result&)> done_;
  std::mutex mutex_;
  std::condition_variable wake_;
  bool stopping_ = false;
  std::thread thread_;
};

}  // namespace gsf::net

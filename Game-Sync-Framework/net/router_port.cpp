#include "router_port.hpp"

#include <miniupnpc.h>
#include <upnpcommands.h>
#include <upnperrors.h>

namespace gsf::net {
namespace {
constexpr int kDiscoverMs = 2000;
constexpr int kLeaseSeconds = 3600;  // if we crash, the router closes the port by itself
constexpr int kPortsToTry = 5;       // another computer may hold the first
constexpr int kOnlyPermanentLeases = 725;

// The router found on this network, if any.
class Router {
 public:
  Router() {
    int error = 0;
    UPNPDev* devices = upnpDiscover(kDiscoverMs, nullptr, nullptr, UPNP_LOCAL_PORT_ANY, 0, 2, &error);
    status_ = devices ? UPNP_GetValidIGD(devices, &urls_, &data_, local_, sizeof local_, public_, sizeof public_) : UPNP_NO_IGD;
    freeUPNPDevlist(devices);
  }
  ~Router() {
    if (status_ != UPNP_NO_IGD) FreeUPNPUrls(&urls_);
  }
  Router(const Router&) = delete;
  Router& operator=(const Router&) = delete;

  int status() const { return status_; }
  std::string publicAddress() const { return public_; }

  int open(uint16_t publicPort, uint16_t localPort) {
    const std::string from = std::to_string(publicPort), to = std::to_string(localPort);
    const auto add = [&](int lease) {
      return UPNP_AddPortMapping(urls_.controlURL, data_.first.servicetype, from.c_str(), to.c_str(), local_,
                                 "Game session", "UDP", nullptr, std::to_string(lease).c_str());
    };
    const int result = add(kLeaseSeconds);
    return result == kOnlyPermanentLeases ? add(0) : result;
  }
  void close(uint16_t publicPort) {
    UPNP_DeletePortMapping(urls_.controlURL, data_.first.servicetype, std::to_string(publicPort).c_str(), "UDP", nullptr);
  }

 private:
  UPNPUrls urls_{};
  IGDdatas data_{};
  char local_[64] = "", public_[64] = "";
  int status_ = UPNP_NO_IGD;
};
}  // namespace

RouterPort::RouterPort(uint16_t localPort, std::function<void(const Result&)> done)
    : done_(std::move(done)), thread_([this, localPort] { run(localPort); }) {}

RouterPort::~RouterPort() {
  {
    const std::lock_guard lock(mutex_);
    stopping_ = true;
  }
  wake_.notify_all();
  thread_.join();
}

bool RouterPort::waitFor(std::chrono::seconds time) {
  std::unique_lock lock(mutex_);
  return !wake_.wait_for(lock, time, [this] { return stopping_; });
}

void RouterPort::run(uint16_t localPort) {
  Router router;
  if (router.status() == UPNP_PRIVATEIP_IGD) {
    return done_({false, "", 0, "the router itself has no public address"});
  }
  if (router.status() != UPNP_CONNECTED_IGD) return done_({false, "", 0, "no router with UPnP was found"});

  int error = 0;
  uint16_t port = localPort;
  for (int i = 0; i < kPortsToTry; ++i) {
    port = static_cast<uint16_t>(localPort + i);
    error = router.open(port, localPort);
    if (error == UPNPCOMMAND_SUCCESS) break;
  }
  if (error != UPNPCOMMAND_SUCCESS) {
    const char* text = strupnperror(error);
    return done_({false, "", 0, std::string("the router refused: ") + (text ? text : "unknown error")});
  }
  done_({true, router.publicAddress(), port, ""});
  while (waitFor(std::chrono::seconds(kLeaseSeconds / 2))) router.open(port, localPort);
  router.close(port);
}

}  // namespace gsf::net

#include "router_port.hpp"

#include <miniupnpc.h>
#include <upnpcommands.h>
#include <upnperrors.h>

#include <random>

namespace gsf::net {
namespace {
constexpr int kDiscoverMs = 2000;
constexpr int kLeaseSeconds = 3600;  // if we crash, the router closes the port by itself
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

  int open(uint16_t port) {
    const std::string number = std::to_string(port);
    const auto add = [&](int lease) {
      return UPNP_AddPortMapping(urls_.controlURL, data_.first.servicetype, number.c_str(), number.c_str(), local_,
                                 "Game session", "UDP", nullptr, std::to_string(lease).c_str());
    };
    const int result = add(kLeaseSeconds);
    return result == kOnlyPermanentLeases ? add(0) : result;
  }
  void close(uint16_t port) {
    UPNP_DeletePortMapping(urls_.controlURL, data_.first.servicetype, std::to_string(port).c_str(), "UDP", nullptr);
  }

 private:
  UPNPUrls urls_{};
  IGDdatas data_{};
  char local_[64] = "", public_[64] = "";
  int status_ = UPNP_NO_IGD;
};
}  // namespace

RouterPorts::RouterPorts(uint16_t first, uint16_t count, std::function<void(const Result&)> done)
    : done_(std::move(done)), thread_([this, first, count] { run(first, count); }) {}

RouterPorts::~RouterPorts() {
  {
    const std::lock_guard lock(mutex_);
    stopping_ = true;
  }
  wake_.notify_all();
  thread_.join();
}

uint16_t RouterPorts::pick() { return static_cast<uint16_t>(20000 + std::random_device{}() % 10000); }

bool RouterPorts::waitFor(std::chrono::seconds time) {
  std::unique_lock lock(mutex_);
  return !wake_.wait_for(lock, time, [this] { return stopping_; });
}

void RouterPorts::run(uint16_t first, uint16_t count) {
  Router router;
  if (router.status() == UPNP_PRIVATEIP_IGD) return done_({false, "", "the router itself has no public address"});
  if (router.status() != UPNP_CONNECTED_IGD) return done_({false, "", "no router with UPnP was found"});

  uint16_t opened = 0;
  int error = UPNPCOMMAND_SUCCESS;
  while (opened < count && (error = router.open(static_cast<uint16_t>(first + opened))) == UPNPCOMMAND_SUCCESS) ++opened;
  if (error == UPNPCOMMAND_SUCCESS) {
    done_({true, router.publicAddress(), ""});
    while (waitFor(std::chrono::seconds(kLeaseSeconds / 2))) {
      for (uint16_t i = 0; i < count; ++i) router.open(static_cast<uint16_t>(first + i));
    }
  } else {
    const char* text = strupnperror(error);
    done_({false, "", std::string("the router refused: ") + (text ? text : "unknown error")});
  }
  for (uint16_t i = 0; i < opened; ++i) router.close(static_cast<uint16_t>(first + i));
}

}  // namespace gsf::net

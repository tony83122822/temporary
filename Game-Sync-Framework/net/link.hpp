// Building blocks shared by both ends of a direct connection.
#pragma once
#include <chrono>
#include <functional>
#include <memory>
#include <mutex>
#include <nlohmann/json.hpp>
#include <rtc/rtc.hpp>
#include <string>
#include <vector>

#include "gsf/protocol.hpp"

namespace gsf::net {

using Json = nlohmann::json;
using Clock = std::chrono::steady_clock;

// The network library calls back on its own threads. Mailbox carries those
// calls to the one thread that owns the game.
class Mailbox {
 public:
  void post(std::function<void()> work) {
    const std::lock_guard lock(mutex_);
    work_.push_back(std::move(work));
  }
  void run() {
    std::vector<std::function<void()>> work;
    {
      const std::lock_guard lock(mutex_);
      work.swap(work_);
    }
    for (auto& w : work) w();
  }

 private:
  std::mutex mutex_;
  std::vector<std::function<void()>> work_;
};

// A JSON WebSocket to the cloud service. Events arrive through the mailbox,
// and never after this object is destroyed.
class ServiceSocket {
 public:
  struct Events {
    std::function<void(const Json&)> message;
    std::function<void()> closed;  // also called if connecting fails
  };
  ServiceSocket(Mailbox& mailbox, const std::string& url, Events events);
  ~ServiceSocket();
  void send(const Json& message);
  void keepAlive();

 private:
  std::shared_ptr<Events> events_;  // reset on destruction
  std::shared_ptr<rtc::WebSocket> socket_;
};

struct LinkOptions {
  std::vector<rtc::IceServer> iceServers;
  // For an open router port. All links share the one local port.
  uint16_t localPort = 0;     // 0 = any
  uint16_t publicPort = 0;    // 0 = same as localPort
  std::string publicAddress;  // empty = the address that STUN finds
  bool control = false;       // the offering side adds a channel for control()
};

// One direct (or relayed) connection to another player.
class PeerLink {
 public:
  struct Events {
    std::function<void(const Json&)> signal;  // pass to the other side's accept()
    std::function<void()> opened;
    std::function<void()> closed;  // called at most once
    std::function<void(Channel, ByteView)> message;
    std::function<void(const Json&)> control;
  };
  PeerLink(Mailbox& mailbox, const LinkOptions& options, bool offering, Events events);
  ~PeerLink();

  void accept(const Json& signal);
  void send(Channel channel, ByteView message);
  // Messages about connections rather than the game. Returns false if there is
  // no open control channel.
  bool sendControl(const Json& message);

  bool isOpen() const { return open_; }
  bool isRelayed();
  bool goesThrough(const std::string& address, uint16_t port);
  uint64_t bytesSent() { return connection_->bytesSent(); }
  size_t waitingBytes() const { return reliable_ ? reliable_->bufferedAmount() : 0; }

 private:
  void adopt(std::shared_ptr<rtc::DataChannel> channel);
  void post(std::function<void()> work);
  void channelOpened();
  void finish();

  Mailbox& mailbox_;
  std::shared_ptr<Events> events_;  // reset on destruction
  uint16_t localPort_, publicPort_;
  std::string publicAddress_;
  std::shared_ptr<rtc::PeerConnection> connection_;
  std::shared_ptr<rtc::DataChannel> reliable_, unreliable_, control_;
  bool open_ = false;
  bool finished_ = false;
};

// A candidate line for an address that the library does not know about.
Json makeCandidate(const std::string& address, uint16_t port, const std::string& mid);

// Reads the {urls, username, credential} form used by browsers.
std::vector<rtc::IceServer> parseIceServers(const Json& list);

// The certificate authorities this computer trusts, in PEM form.
const std::string& trustedCertificates();

std::string urlEncode(const std::string& text);

}  // namespace gsf::net

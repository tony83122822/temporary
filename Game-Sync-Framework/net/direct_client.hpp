// Runs a Client over a direct link, falling back to the relay and
// reconnecting after a break.
#pragma once
#include "gsf/client.hpp"
#include "link.hpp"

namespace gsf::net {

struct DirectClientOptions {
  std::string service;
  std::string room;
  std::string playerName;
  std::chrono::milliseconds directTime{12000};  // before asking for the relay
  std::chrono::seconds giveUpAfter{120};        // without any connection
};

class DirectClient {
 public:
  enum class Status { Connecting, Direct, Relayed, Ended };

  DirectClient(World& world, DirectClientOptions options);
  ~DirectClient();

  // Call once per tick from the thread that owns the world.
  void update();
  void leave();

  Client& client() { return client_; }
  Status status() const { return status_; }
  // Why the session ended, in words suitable for the player.
  const std::string& endReason() const { return endReason_; }

  // Closes the link as a network failure would. For testing.
  void breakLink();

 private:
  void openService();
  void onService(const Json& m);
  void openLink(std::vector<rtc::IceServer> iceServers);
  void retry();
  void end(std::string reason);

  DirectClientOptions options_;
  Mailbox mailbox_;
  std::unique_ptr<PeerLink> link_;
  std::unique_ptr<ServiceSocket> service_;
  Client client_;
  Status status_ = Status::Connecting;
  std::string endReason_;
  std::string relayProblem_;
  bool askedForRelay_ = false;
  Clock::time_point deadline_{};  // for the current step
  Clock::time_point retryAt_ = Clock::time_point::max();
  Clock::time_point lastConnected_ = Clock::now();
  std::chrono::seconds retryDelay_{1};
};

}  // namespace gsf::net

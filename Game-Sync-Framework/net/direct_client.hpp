// Runs a Client over a direct link, falling back to the relay and
// reconnecting after a break.
#pragma once
#include "gsf/client.hpp"
#include "link.hpp"
#include "player_relay.hpp"
#include "router_port.hpp"

namespace gsf::net {

struct DirectClientOptions {
  std::string service;
  std::string room;
  std::string playerName;
  std::chrono::milliseconds directTime{12000};  // before asking for the relay
  std::chrono::seconds giveUpAfter{120};        // without any connection
  // Pass packets on for players who cannot reach the host. This opens ports on
  // this player's router and uses their upload, so ask the player first.
  bool relayForOthers = false;
};

class DirectClient {
 public:
  enum class Status { Connecting, Direct, ThroughPlayer, Relayed, Ended };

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
  void openLink(const std::vector<rtc::IceServer>& iceServers);
  void onControl(const Json& m);
  void askForCloudRelay();
  void announceRelay();
  void retry();
  bool isConnected() const { return status_ != Status::Connecting && status_ != Status::Ended; }
  void end(std::string reason);

  DirectClientOptions options_;
  Mailbox mailbox_;
  std::unique_ptr<PeerLink> link_;
  std::unique_ptr<ServiceSocket> service_;
  Client client_;
  Status status_ = Status::Connecting;
  std::string endReason_;
  std::string relayProblem_;
  // What is being tried now, in this order.
  enum class Step { Direct, AskPlayers, ThroughPlayer, CloudRelay } step_ = Step::Direct;
  std::vector<rtc::IceServer> iceServers_;
  std::string viaAddress_;  // the relaying player's
  uint16_t viaPort_ = 0;
  Clock::time_point deadline_{};  // for the current step
  Clock::time_point retryAt_ = Clock::time_point::max();
  Clock::time_point lastConnected_ = Clock::now();
  std::chrono::seconds retryDelay_{1};

  // Used if relayForOthers is set.
  std::unique_ptr<PlayerRelay> relay_;
  std::string relayAddress_;  // empty until the router's ports are open
  uint16_t relayPort_ = 0;
  bool announced_ = false;    // to the host, over the current link
  std::unique_ptr<RouterPorts> routerPorts_;  // last, so its thread stops first
};

}  // namespace gsf::net

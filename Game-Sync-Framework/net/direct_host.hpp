// Runs a Host over direct links, with the cloud service used only to let
// players find it.
#pragma once
#include <map>

#include "gsf/host.hpp"
#include "link.hpp"
#include "router_port.hpp"

namespace gsf::net {

struct DirectHostOptions {
  std::string service;  // e.g. wss://game-sync.example.workers.dev
  std::string game;     // players see only rooms of the same game
  std::string roomName;
  std::string playerName;
  bool listed = true;
  uint16_t localPort = 0;   // set both for a router port opened by hand
  uint16_t publicPort = 0;
  bool openRouterPort = true;  // ask the router, unless localPort is set
  HostConfig host;
};

class DirectHost {
 public:
  DirectHost(World& world, DirectHostOptions options);
  ~DirectHost();

  // Call once per tick from the thread that owns the world.
  void update();
  // Ends the session for everyone. Allow a moment for messages to leave
  // before destroying the object.
  void close(std::string_view reason);

  Host& host() { return host_; }
  // Empty until the service has answered.
  const std::string& room() const { return room_; }
  // Empty while the router is being asked, and if it is not asked.
  const std::string& routerStatus() const { return routerStatus_; }

 private:
  struct Peer {
    std::unique_ptr<PeerLink> link;
    std::string client;  // id given by the service
    Clock::time_point created;
    bool closing = false;
  };

  void openService();
  void onService(const Json& m);
  void addPeer(const std::string& client, const Json& offer);
  void removePeer(ConnectionId id);
  void housekeeping();
  static SessionToken makeToken();

  DirectHostOptions options_;
  Mailbox mailbox_;
  std::map<ConnectionId, Peer> peers_;
  std::vector<std::pair<ConnectionId, Clock::time_point>> dropping_;
  ConnectionId nextConnection_ = 1;
  Host host_;
  std::unique_ptr<ServiceSocket> service_;
  std::string publicAddress_, routerStatus_;
  std::string room_, key_;
  std::vector<rtc::IceServer> iceServers_;
  bool serviceUp_ = false;
  bool closed_ = false;
  Clock::time_point retryAt_{}, nextHousekeeping_{}, nextStatus_{};
  std::chrono::seconds retryDelay_{1};
  size_t reportedPlayers_ = 0;
  std::unique_ptr<RouterPort> routerPort_;  // last, so its thread stops first
};

}  // namespace gsf::net

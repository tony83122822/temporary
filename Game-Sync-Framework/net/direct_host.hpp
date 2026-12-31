// Runs a Host over direct links, with the cloud service used only to let
// players find it.
#pragma once
#include <map>
#include <optional>

#include "gsf/host.hpp"
#include "link.hpp"
#include "router_port.hpp"

namespace gsf::net {

struct DirectHostOptions {
  std::string service;  // e.g. wss://game-sync.example.workers.dev
  std::string game;     // players see only rooms of the same game
  std::string roomName;
  std::string playerName;
  std::string relayCode;  // lets players use the service's relay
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
  // Empty until the service has answered about the relay code, if there is one.
  const std::string& relayStatus() const { return relayStatus_; }

 private:
  // A place on another player's PlayerRelay.
  struct Lane {
    ConnectionId relay;
    size_t number;
    Clock::time_point reserved;
  };
  struct Peer {
    std::unique_ptr<PeerLink> link;
    std::string client;  // id given by the service
    Clock::time_point created;
    std::string offer;  // its ICE name is needed for a relay
    std::optional<Lane> via;

    // Set if this player passes packets on for others.
    std::string relayAddress;
    uint16_t relayPort = 0;
    std::vector<bool> laneUsed;
  };

  void openService();
  void onService(const Json& m);
  void addPeer(const std::string& client, const Json& offer);
  void removePeer(ConnectionId id);
  void onControl(ConnectionId id, const Json& m);
  void offerRelay(const std::string& client);
  void startRelay(ConnectionId id, const Json& answer);
  void release(const Lane& lane);
  void housekeeping();
  static SessionToken makeToken();

  DirectHostOptions options_;
  Mailbox mailbox_;
  std::map<ConnectionId, Peer> peers_;
  std::map<std::string, Lane> reserved_;  // by client, until its new link starts
  std::vector<std::pair<ConnectionId, Clock::time_point>> dropping_;
  ConnectionId nextConnection_ = 1;
  Host host_;
  std::unique_ptr<ServiceSocket> service_;
  std::string publicAddress_, routerStatus_, relayStatus_;
  std::string room_, key_;
  std::vector<rtc::IceServer> iceServers_;
  bool serviceUp_ = false;
  bool closed_ = false;
  Clock::time_point retryAt_{}, nextHousekeeping_{}, nextStatus_{};
  std::chrono::seconds retryDelay_{1};
  size_t reportedPlayers_ = 0;
  std::unique_ptr<RouterPorts> routerPorts_;  // last, so its thread stops first
};

}  // namespace gsf::net

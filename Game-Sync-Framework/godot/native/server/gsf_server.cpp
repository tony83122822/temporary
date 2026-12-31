// Dedicated server: the framework's Host running the factory game, reached
// over ENet. Host does all the synchronisation; this file only moves bytes
// and keeps time.
#include <enet/enet.h>

#include <algorithm>
#include <chrono>
#include <csignal>
#include <cstdio>
#include <map>
#include <random>

#include "factory.hpp"
#include "gsf/host.hpp"
#include "options.hpp"

namespace {
volatile std::sig_atomic_t stopRequested = 0;

constexpr size_t kChannels = 2;  // gsf::Channel: reliable, unreliable
constexpr size_t kMaxLinks = 32;  // more than the player limit, so extras can be told why

constexpr const char* kUsage =
    "Usage: gsf_server [options]\n"
    "  --port N      UDP port (default 7777)\n"
    "  --bind IP     listen on one address only (default: all)\n"
    "  --players N   most players (default 5)\n"
    "  --seconds N   stop after this long\n"
    "  --report      print statistics every 5 seconds\n";

gsf::SessionToken makeToken() {
  std::random_device random;  // the operating system's secure source on Windows
  gsf::SessionToken token;
  for (auto& byte : token) byte = static_cast<uint8_t>(random());
  return token;
}
}  // namespace

int main(int argc, char** argv) {
  const auto o = readOptions(argc, argv, kUsage);
  std::setvbuf(stdout, nullptr, _IONBF, 0);
  std::signal(SIGINT, [](int) { stopRequested = 1; });
  std::signal(SIGTERM, [](int) { stopRequested = 1; });

  if (enet_initialize() != 0) {
    std::fputs("cannot start networking\n", stderr);
    return 1;
  }
  ENetAddress address{};
  address.host = ENET_HOST_ANY;
  address.port = static_cast<enet_uint16>(std::atoi(get(o, "port", "7777").c_str()));
  if (o.contains("bind") && enet_address_set_host_ip(&address, get(o, "bind", "").c_str()) != 0) {
    std::fputs("--bind needs an IPv4 address\n", stderr);
    return 2;
  }
  ENetHost* net = enet_host_create(&address, kMaxLinks, kChannels, 0, 0);
  if (!net) {
    std::fprintf(stderr, "cannot listen on UDP port %u\n", address.port);
    return 1;
  }

  std::map<gsf::ConnectionId, ENetPeer*> peers;
  gsf::ConnectionId nextConnection = 1;

  const auto send = [&peers](gsf::ConnectionId id, gsf::Channel channel, gsf::ByteView data) {
    const auto it = peers.find(id);
    if (it == peers.end()) return;
    const enet_uint32 flags = channel == gsf::Channel::Reliable ? ENET_PACKET_FLAG_RELIABLE : 0;
    ENetPacket* packet = enet_packet_create(data.data(), data.size(), flags);
    if (enet_peer_send(it->second, static_cast<enet_uint8>(channel), packet) < 0) enet_packet_destroy(packet);
  };
  const auto drop = [&peers](gsf::ConnectionId id) {
    if (const auto it = peers.find(id); it != peers.end()) enet_peer_disconnect_later(it->second, 0);
  };

  factory::Factory world;
  gsf::HostConfig config;
  // Host always holds one seat for a local player. A dedicated server has
  // none, so it gets an extra seat that clients do not show.
  config.maxPlayers = static_cast<uint32_t>(std::max(1, std::atoi(get(o, "players", "5").c_str()))) + 1;
  gsf::Host host(world, config, "server", send, drop, makeToken);

  const auto connectionOf = [](const ENetPeer* peer) {
    return static_cast<gsf::ConnectionId>(reinterpret_cast<uintptr_t>(peer->data));
  };
  const auto handle = [&](ENetEvent& event) {
    if (event.type == ENET_EVENT_TYPE_CONNECT) {
      const gsf::ConnectionId id = nextConnection++;
      event.peer->data = reinterpret_cast<void*>(static_cast<uintptr_t>(id));
      peers[id] = event.peer;
      host.connected(id);
    } else if (event.type == ENET_EVENT_TYPE_DISCONNECT) {
      const gsf::ConnectionId id = connectionOf(event.peer);
      peers.erase(id);
      host.disconnected(id);
    } else if (event.type == ENET_EVENT_TYPE_RECEIVE) {
      const auto channel = event.channelID == 0 ? gsf::Channel::Reliable : gsf::Channel::Unreliable;
      host.receive(connectionOf(event.peer), channel, {event.packet->data, event.packet->dataLength});
      enet_packet_destroy(event.packet);
    }
  };

  using Clock = std::chrono::steady_clock;
  const auto tickTime = std::chrono::milliseconds(1000 / config.ticksPerSecond);
  const long seconds = std::atol(get(o, "seconds", "0").c_str());
  const auto start = Clock::now();
  auto next = start + tickTime;
  std::printf("listening on UDP port %u\n", address.port);

  while (!stopRequested && (seconds == 0 || Clock::now() - start < std::chrono::seconds(seconds))) {
    const auto wait = std::chrono::duration_cast<std::chrono::milliseconds>(next - Clock::now()).count();
    ENetEvent event;
    if (enet_host_service(net, &event, wait > 0 ? static_cast<enet_uint32>(wait) : 0) > 0) {
      do handle(event);
      while (enet_host_check_events(net, &event) > 0);
    }
    if (Clock::now() < next) continue;
    host.step();
    next += tickTime;
    if (o.contains("report") && host.tick() % (5 * config.ticksPerSecond) == 0) {
      const auto& s = host.stats();
      std::printf("tick %llu, links %zu, sent %llu bytes, %llu snapshots, %llu replays, %llu repairs\n",
                  static_cast<unsigned long long>(host.tick()), peers.size(),
                  static_cast<unsigned long long>(s.reliableBytes + s.unreliableBytes),
                  static_cast<unsigned long long>(s.snapshots), static_cast<unsigned long long>(s.replays),
                  static_cast<unsigned long long>(s.regionsRepaired));
    }
  }

  host.close("server stopped");
  for (const auto& [id, peer] : peers) enet_peer_disconnect_later(peer, 0);
  ENetEvent event;
  for (int i = 0; i < 20; ++i) {  // let the goodbye reach everyone
    while (enet_host_service(net, &event, 25) > 0) handle(event);
  }
  enet_host_destroy(net);
  enet_deinitialize();
}

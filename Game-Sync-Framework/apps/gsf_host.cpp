// Hosts the sample factory game.
#include <csignal>
#include <fstream>
#include <iterator>
#include <thread>

#include "../games/factory/factory.hpp"
#include "../net/direct_host.hpp"
#include "options.hpp"

namespace {
volatile std::sig_atomic_t stopRequested = 0;

constexpr const char* kUsage =
    "Usage: gsf_host --service URL [options]\n"
    "  --service URL     cloud service, e.g. wss://game-sync.NAME.workers.dev\n"
    "  --room NAME       name shown in the room list\n"
    "  --player NAME     your name\n"
    "  --players N       most players, including you (default 5)\n"
    "  --unlisted        join by room id only\n"
    "  --port N          use this UDP port, for a router port opened by hand\n"
    "  --no-upnp         do not ask the router to open a port\n"
    "  --public-port N   the port opened on the router, if different\n"
    "  --relay-code CODE let players use the service's relay, if it is set up\n"
    "  --save FILE       load this save if it exists, and write it on exit\n"
    "  --seconds N       stop after this long\n"
    "  --report          print a world hash every 5 seconds\n";

uint32_t worldHash(const gsf::World& world) {
  gsf::Writer w;
  for (uint32_t i = 0; i < world.regionCount(); ++i) w.u32(world.hashRegion(i));
  return gsf::hashBytes(w.bytes());
}
}  // namespace

int main(int argc, char** argv) {
  const auto o = readOptions(argc, argv, kUsage);
  if (!o.contains("service")) {
    std::fputs(kUsage, stderr);
    return 2;
  }
  std::setvbuf(stdout, nullptr, _IONBF, 0);
  std::signal(SIGINT, [](int) { stopRequested = 1; });
  std::signal(SIGTERM, [](int) { stopRequested = 1; });

  gsf::net::DirectHostOptions options;
  options.service = get(o, "service", "");
  options.game = "factory";
  options.roomName = get(o, "room", "Factory");
  options.playerName = get(o, "player", "host");
  options.relayCode = get(o, "relay-code", "");
  options.listed = !o.contains("unlisted");
  options.localPort = static_cast<uint16_t>(std::atoi(get(o, "port", "0").c_str()));
  options.publicPort = static_cast<uint16_t>(std::atoi(get(o, "public-port", "0").c_str()));
  options.openRouterPort = !o.contains("no-upnp");
  options.host.maxPlayers = static_cast<uint32_t>(std::atoi(get(o, "players", "5").c_str()));

  factory::Factory world;
  gsf::net::DirectHost session(world, options);
  const std::string savePath = get(o, "save", "");
  if (!savePath.empty()) {
    if (std::ifstream file(savePath, std::ios::binary); file) {
      const gsf::Bytes data((std::istreambuf_iterator<char>(file)), {});
      if (!session.host().load(data)) {
        std::fprintf(stderr, "%s is not a usable save\n", savePath.c_str());
        return 1;
      }
      std::printf("loaded tick %llu\n", static_cast<unsigned long long>(session.host().tick()));
    }
  }

  const auto tickTime = std::chrono::nanoseconds(1'000'000'000 / options.host.ticksPerSecond);
  const long seconds = std::atol(get(o, "seconds", "0").c_str());
  const auto start = gsf::net::Clock::now();
  auto next = start;
  std::string announced, router, relay;
  size_t online = 1;
  while (!stopRequested && (seconds == 0 || gsf::net::Clock::now() - start < std::chrono::seconds(seconds))) {
    session.update();
    if (session.room() != announced) {
      announced = session.room();
      std::printf("room %s\n", announced.c_str());
      // ws:// becomes http://, and wss:// becomes https://.
      std::printf("browser link http%s/factory.html?room=%s\n", options.service.substr(2).c_str(), announced.c_str());
    }
    if (session.routerStatus() != router) {
      router = session.routerStatus();
      std::printf("router port %s\n", router.c_str());
    }
    if (session.relayStatus() != relay) {
      relay = session.relayStatus();
      std::printf("relay %s\n", relay.c_str());
    }
    size_t now = 0;
    for (const auto& p : session.host().players()) now += p.connected;
    if (now != online) std::printf("players %zu\n", online = now);
    if (o.contains("report") && session.host().tick() % 100 == 0) {
      std::printf("hash %llu %08x\n", static_cast<unsigned long long>(session.host().tick()), worldHash(world));
    }
    next += tickTime;
    std::this_thread::sleep_until(next);
  }

  if (!savePath.empty()) {
    const gsf::Bytes data = session.host().save();
    std::ofstream(savePath, std::ios::binary).write(reinterpret_cast<const char*>(data.data()), static_cast<std::streamsize>(data.size()));
    std::printf("saved tick %llu\n", static_cast<unsigned long long>(session.host().tick()));
  }
  session.close("host left");
  const auto& s = session.host().stats();
  std::printf("sent %llu bytes, %llu snapshots, %llu replays\n",
              static_cast<unsigned long long>(s.reliableBytes + s.unreliableBytes),
              static_cast<unsigned long long>(s.snapshots), static_cast<unsigned long long>(s.replays));
  for (int i = 0; i < 20; ++i) {  // let the goodbye reach everyone
    session.update();
    std::this_thread::sleep_for(tickTime);
  }
}

// Joins a hosted factory game without graphics. With --bot it also builds.
#include <csignal>
#include <random>
#include <thread>

#include "../games/factory/factory.hpp"
#include "../net/direct_client.hpp"
#include "options.hpp"

namespace {
volatile std::sig_atomic_t stopRequested = 0;

constexpr const char* kUsage =
    "Usage: gsf_join --service URL --room ID [options]\n"
    "  --player NAME      your name\n"
    "  --relay            pass packets on for players who cannot reach the host\n"
    "                     (opens ports on your router over UPnP)\n"
    "  --bot N            build and remove things, using N as the random seed\n"
    "  --seconds N        leave after this long\n"
    "  --report           print a world hash every 5 seconds\n"
    "  --direct-time N    seconds to try a direct link before asking for the relay\n"
    "  --break-after N    cut the link once after N seconds, to test catch-up\n";

uint32_t worldHash(const gsf::World& world) {
  gsf::Writer w;
  for (uint32_t i = 0; i < world.regionCount(); ++i) w.u32(world.hashRegion(i));
  return gsf::hashBytes(w.bytes());
}
}  // namespace

int main(int argc, char** argv) {
  using factory::Factory;
  using Status = gsf::net::DirectClient::Status;
  const auto o = readOptions(argc, argv, kUsage);
  if (!o.contains("service") || !o.contains("room")) {
    std::fputs(kUsage, stderr);
    return 2;
  }
  std::setvbuf(stdout, nullptr, _IONBF, 0);
  std::signal(SIGINT, [](int) { stopRequested = 1; });
  std::signal(SIGTERM, [](int) { stopRequested = 1; });

  gsf::net::DirectClientOptions options;
  options.service = get(o, "service", "");
  options.room = get(o, "room", "");
  options.playerName = get(o, "player", "player");
  options.relayForOthers = o.contains("relay");
  options.directTime = std::chrono::seconds(std::atoi(get(o, "direct-time", "12").c_str()));

  Factory world;
  gsf::net::DirectClient session(world, options);
  std::mt19937 rng(static_cast<uint32_t>(std::atoi(get(o, "bot", "1").c_str())));
  const long seconds = std::atol(get(o, "seconds", "0").c_str());
  const long breakAfter = std::atol(get(o, "break-after", "0").c_str());
  const auto start = gsf::net::Clock::now();
  auto next = start;
  bool broken = false;
  Status shown = Status::Connecting;
  uint64_t reported = 0;
  int32_t walked = 0;
  while (!stopRequested && session.status() != Status::Ended) {
    const auto elapsed = gsf::net::Clock::now() - start;
    if (seconds > 0 && elapsed >= std::chrono::seconds(seconds)) break;
    if (breakAfter > 0 && !broken && elapsed >= std::chrono::seconds(breakAfter)) {
      broken = true;
      std::printf("breaking the link\n");
      session.breakLink();
    }
    session.update();
    gsf::Client& client = session.client();
    if (session.status() != shown) {
      shown = session.status();
      std::printf("%s\n", shown == Status::Direct          ? "connected directly"
                          : shown == Status::ThroughPlayer ? "connected through another player"
                          : shown == Status::Relayed       ? "connected through the relay"
                                                           : "connecting");
    }
    client.setPosition({walked += 16, 0, 0});
    if (o.contains("bot") && rng() % 10 == 0) {
      const int x = static_cast<int>(rng() % Factory::kSize), y = static_cast<int>(rng() % Factory::kSize);
      client.submit(rng() % 6 == 0 ? Factory::remove(x, y)
                                   : Factory::build(x, y, static_cast<factory::Kind>(1 + rng() % 4), static_cast<factory::Dir>(rng() % 4)));
    }
    if (o.contains("report") && client.tick() % 100 == 0 && client.tick() != reported) {
      reported = client.tick();
      std::printf("hash %llu %08x\n", static_cast<unsigned long long>(reported), worldHash(world));
    }
    next += std::chrono::milliseconds(1000 / client.ticksPerSecond());
    std::this_thread::sleep_until(next);
  }
  const auto& s = session.client().stats();
  std::printf("desyncs %llu, repairs %llu, snapshots %llu, replays %llu\n", static_cast<unsigned long long>(s.desyncedRegions),
              static_cast<unsigned long long>(s.repairedRegions), static_cast<unsigned long long>(s.snapshots),
              static_cast<unsigned long long>(s.replays));
  std::printf("ended: %s\n", session.status() == Status::Ended ? session.endReason().c_str() : "you left");
}

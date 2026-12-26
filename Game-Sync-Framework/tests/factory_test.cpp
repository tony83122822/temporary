#include <random>

#include "../games/factory/factory.hpp"
#include "check.hpp"
#include "sim_net.hpp"

using namespace factory;

static void integers_round_trip() {
  gsf::Writer w;
  const int64_t values[] = {0, 1, -1, 127, 128, -300, INT64_MAX, INT64_MIN};
  for (int64_t v : values) w.sint(v);
  w.uint(UINT64_MAX);
  gsf::Reader r(w.bytes());
  for (int64_t v : values) CHECK(r.sint() == v);
  CHECK(r.uint() == UINT64_MAX);
  CHECK(r.done());
  r.u8();
  CHECK(!r.ok());
}

static void production_line_makes_gears() {
  Factory f;
  for (const auto& c : productionLine(4, 4, 3)) f.apply(1, c);
  for (uint64_t t = 1; t <= 2000; ++t) f.step(t);
  const Tile& chest = f.at(12, 4);
  CHECK(chest.kind == Kind::Chest);
  // One ore per 40 ticks and two ore per gear: at most 25 in 2000 ticks.
  CHECK(chest.stock[1] >= 20 && chest.stock[1] <= 25);
}

static void belts_keep_items_apart_when_blocked() {
  Factory f;
  f.apply(1, Factory::build(0, 0, Kind::Miner, Dir::East));
  f.apply(1, Factory::build(1, 0, Kind::Belt, Dir::East));  // leads nowhere
  for (uint64_t t = 1; t <= 1000; ++t) f.step(t);
  const Tile& belt = f.at(1, 0);
  CHECK(belt.beltCount == 4);
  CHECK(belt.belt[0].pos == 255);
  for (int i = 1; i < 4; ++i) CHECK(belt.belt[i - 1].pos - belt.belt[i].pos >= Factory::kBeltSpacing - 1);
}

static void invalid_commands_change_nothing() {
  Factory f;
  const uint32_t before = f.hashRegion(0);
  f.apply(1, {});
  f.apply(1, Factory::build(500, 0, Kind::Belt, Dir::East));
  f.apply(1, Factory::build(0, 0, static_cast<Kind>(9), Dir::East));
  f.apply(1, Factory::build(0, 0, Kind::Belt, static_cast<Dir>(7)));
  CHECK(f.hashRegion(0) == before);
}

static void regions_round_trip_and_reject_damage() {
  std::mt19937 rng(7);
  Factory a, b;
  for (int i = 0; i < 3000; ++i) {
    a.apply(1, Factory::build(static_cast<int>(rng() % 128), static_cast<int>(rng() % 128),
                              static_cast<Kind>(1 + rng() % 4), static_cast<Dir>(rng() % 4)));
  }
  for (uint64_t t = 1; t <= 500; ++t) a.step(t);
  for (uint32_t i = 0; i < a.regionCount(); ++i) {
    gsf::Writer w;
    a.writeRegion(i, w);
    gsf::Reader r(w.bytes());
    CHECK(b.readRegion(i, r) && r.done());
    CHECK(a.hashRegion(i) == b.hashRegion(i));

    // A truncated region is refused and leaves the old contents alone.
    const uint32_t before = b.hashRegion(i);
    gsf::Reader cut(gsf::ByteView(w.bytes()).first(w.size() / 2));
    CHECK(!b.readRegion(i, cut));
    CHECK(b.hashRegion(i) == before);
  }
}

// The same number must come out of every compiler and platform.
static void result_is_identical_on_every_platform() {
  std::mt19937 rng(42);
  Factory f;
  for (uint64_t t = 1; t <= 3000; ++t) {
    const int x = static_cast<int>(rng() % 128), y = static_cast<int>(rng() % 128);
    if (rng() % 8 == 0) f.apply(1, Factory::remove(x, y));
    else {
      // Separate statements: compilers order function arguments differently.
      const auto kind = static_cast<Kind>(1 + rng() % 4);
      const auto dir = static_cast<Dir>(rng() % 4);
      f.apply(1, Factory::build(x, y, kind, dir));
    }
    f.step(t);
  }
  gsf::Writer w;
  for (uint32_t i = 0; i < f.regionCount(); ++i) w.u32(f.hashRegion(i));
  const uint32_t hash = gsf::hashBytes(w.bytes());
  std::printf("    world hash %08x\n", hash);
  CHECK(hash == 0x670d2148);
}

int main() {
  RUN(integers_round_trip);
  RUN(production_line_makes_gears);
  RUN(belts_keep_items_apart_when_blocked);
  RUN(invalid_commands_change_nothing);
  RUN(regions_round_trip_and_reject_damage);
  RUN(result_is_identical_on_every_platform);
}

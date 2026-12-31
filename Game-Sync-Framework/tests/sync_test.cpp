#include "sim_net.hpp"

using namespace factory;
using gsf::Client;

static void clients_match_the_host() {
  SimNet net;
  auto& a = net.add("ann");
  auto& b = net.add("bob");
  net.tick(10);
  for (const auto& c : productionLine(2, 3, 5)) a.client->submit(c);
  for (const auto& c : productionLine(2, 40, 20)) b.client->submit(c);
  for (const auto& c : productionLine(60, 3, 8)) net.host->submit(c);
  net.tick(2000);
  net.settle();
  for (auto* p : {&a, &b}) {
    CHECK(p->client->state() == Client::State::Playing);
    CHECK(p->client->tick() + 2 > net.host->tick());
    CHECK(p->client->unconfirmedCommands() == 0);
    CHECK(p->client->stats().desyncedRegions == 0);
    CHECK(p->client->stats().snapshots == 1);
  }
  CHECK(a.world.at(14, 3).stock[1] > 10);
  CHECK(SimNet::same(a.world, b.world));
}

static void short_break_is_replayed_not_resent() {
  SimNet net;
  auto& a = net.add("ann");
  net.tick(20);
  for (const auto& c : productionLine(2, 3, 5)) a.client->submit(c);
  net.tick(100);
  net.cut(a);
  a.client->submit(Factory::build(100, 100, Kind::Chest, Dir::East));  // made while offline
  for (const auto& c : productionLine(30, 30, 5)) net.host->submit(c);
  net.tick(400);
  const uint64_t before = net.host->stats().reliableBytes;
  net.link(a);
  net.tick(200);
  net.settle();
  CHECK(net.host->stats().replays == 1);
  CHECK(net.host->stats().snapshots == 1);
  CHECK(net.host->stats().reliableBytes - before < 6000);
  CHECK(a.client->stats().desyncedRegions == 0);
  CHECK(a.world.at(30, 30).kind == Kind::Miner);
  CHECK(net.world.at(100, 100).kind == Kind::Chest);
  CHECK(a.world.at(100, 100).kind == Kind::Chest);
  CHECK(a.client->playerId() == 2);
}

static void long_break_gets_a_snapshot() {
  gsf::HostConfig config;
  config.logTicks = 200;
  SimNet net(config);
  auto& a = net.add("ann");
  net.tick(20);
  net.cut(a);
  for (const auto& c : productionLine(30, 30, 5)) net.host->submit(c);
  net.tick(500);
  net.link(a);
  net.tick(100);
  net.settle();
  CHECK(net.host->stats().replays == 0);
  CHECK(a.client->stats().snapshots == 2);
  CHECK(a.client->stats().desyncedRegions == 0);
  CHECK(a.world.at(30, 30).kind == Kind::Miner);
}

static void commands_in_flight_during_a_break_run_exactly_once() {
  SimNet net({}, 5);
  auto& a = net.add("ann");
  net.tick(30);
  // Build then remove: running "build" twice would leave the tile occupied.
  for (int round = 0; round < 40; ++round) {
    a.client->submit(Factory::build(9, 9, Kind::Belt, Dir::East));
    a.client->submit(Factory::remove(9, 9));
    net.tick(round % 7);
    net.cut(a);
    net.tick(3);
    net.link(a);
    net.tick(round % 13);
  }
  net.tick(100);
  net.settle();
  CHECK(a.client->unconfirmedCommands() == 0);
  CHECK(net.world.at(9, 9).kind == Kind::Empty);
  CHECK(a.client->stats().desyncedRegions == 0);
}

static void damage_is_repaired_by_region() {
  SimNet net;
  auto& a = net.add("ann");
  net.tick(20);
  for (const auto& c : productionLine(2, 3, 5)) a.client->submit(c);
  net.tick(300);
  a.world.mutableAt(14, 3).stock[1] += 1000;  // chest contents
  a.world.mutableAt(90, 90).kind = Kind::Chest;
  net.tick(200);
  net.settle();
  CHECK(a.client->stats().desyncedRegions >= 2);
  CHECK(a.client->stats().repairedRegions >= 2);
  CHECK(a.client->stats().snapshots == 1);  // no full download
  CHECK(a.world.at(90, 90).kind == Kind::Empty);
  CHECK(a.world.at(14, 3).stock[1] < 1000);
  const uint64_t repaired = a.client->stats().desyncedRegions;
  net.tick(400);
  CHECK(a.client->stats().desyncedRegions == repaired);  // and it stays fixed
}

static void constant_damage_falls_back_to_a_snapshot() {
  SimNet net;
  auto& a = net.add("ann");
  net.tick(20);
  for (int i = 0; i < 12; ++i) {
    a.world.mutableAt(i * 10, 90).kind = Kind::Chest;
    net.tick(40);
  }
  CHECK(a.client->stats().snapshots >= 2);
  net.tick(400);
  const uint64_t seen = a.client->stats().desyncedRegions;
  net.tick(200);
  CHECK(a.client->stats().desyncedRegions == seen);
}

static void large_replays_are_split() {
  gsf::HostConfig config;
  config.messageSize = 500;
  SimNet net(config);
  auto& a = net.add("ann");
  net.tick(20);
  net.cut(a);
  std::mt19937 rng(5);
  for (int i = 0; i < 3000; ++i) {
    net.host->submit(Factory::build(static_cast<int>(rng() % 128), static_cast<int>(rng() % 128), Kind::Belt,
                                    static_cast<Dir>(rng() % 4)));
    if (i % 3 == 0) net.tick();
  }
  net.link(a);
  net.tick(5);
  size_t largest = 0;
  for (const auto& p : net.packets) largest = std::max(largest, p.data.size());
  CHECK(largest < 1500);
  net.tick(400);
  net.settle();
  CHECK(net.host->stats().replays == 1);
  CHECK(a.client->stats().desyncedRegions == 0);
  CHECK(SimNet::same(a.world, net.world));
}

static void session_limits_are_enforced() {
  SimNet net;
  for (int i = 0; i < 4; ++i) net.add("p" + std::to_string(i));
  net.tick(10);
  auto& extra = net.add("extra");
  net.tick(10);
  CHECK(extra.client->state() == Client::State::Refused);
  CHECK(extra.client->refusal() == gsf::Refusal::Full);
  CHECK(net.dropped.size() == 1);
  // A seat frees up when someone leaves.
  net.cut(*net.peers[0]);
  extra.connection = 0;
  net.link(extra);
  net.tick(10);
  CHECK(extra.client->state() == Client::State::Playing);

  auto& spammer = *net.peers[1];
  for (int i = 0; i < 500; ++i) spammer.client->submit(Factory::remove(1, 1));
  net.tick(10);
  CHECK(spammer.client->refusal() == gsf::Refusal::TooFast);
}

static void a_new_link_replaces_a_dead_one() {
  SimNet net;
  auto& a = net.add("ann");
  net.tick(20);
  const auto old = a.connection;
  a.client->disconnected();  // the host has not noticed
  net.link(a);
  net.tick(20);
  CHECK(a.client->state() == Client::State::Playing);
  CHECK(a.client->playerId() == 2);
  CHECK(net.dropped.size() == 1 && net.dropped[0] == old);
  CHECK(net.host->players().size() == 2);
}

static void positions_and_roster_reach_others() {
  SimNet net;
  auto& a = net.add("ann");
  auto& b = net.add("bob");
  net.tick(10);
  for (int i = 0; i < 100; ++i) {
    a.client->setPosition({i * 256, -i * 256, 7});
    net.host->setPosition({5, 6, 0});
    net.tick();
  }
  net.tick(20);
  a.client->setPosition({9999, 1, 8});
  for (int i = 0; i < 30; ++i) {
    a.client->setPosition({9999, 1, 8});
    net.tick();
  }
  CHECK(b.client->position(a.client->playerId()).x == 9999);
  CHECK(b.client->position(a.client->playerId()).status == 8);
  CHECK(b.client->position(gsf::Host::kHostPlayer).y == 6);
  CHECK(b.client->players().size() == 3);
  CHECK(b.client->players()[1].name == "ann");
  net.cut(a);
  net.tick(10);
  CHECK(!b.client->players()[1].connected);
}

static void closing_ends_the_session_and_the_save_restores_it() {
  SimNet net;
  auto& a = net.add("ann");
  net.tick(10);
  for (const auto& c : productionLine(2, 3, 5)) a.client->submit(c);
  net.tick(500);
  const gsf::Bytes save = net.host->save();
  net.host->close("host left");
  net.tick(10);
  CHECK(a.client->state() == Client::State::Closed);
  CHECK(a.client->closeReason() == "host left");

  SimNet later;
  CHECK(later.host->load(save));
  CHECK(SimNet::same(later.world, net.world));
  auto& c = later.add("cat");
  later.tick(100);
  later.settle();
  CHECK(c.client->tick() > 500);
  CHECK(c.client->stats().desyncedRegions == 0);
  CHECK(!later.host->load(gsf::ByteView(save).first(save.size() - 1)));
}

static void random_bytes_never_crash_either_side() {
  SimNet net;
  std::mt19937 rng(99);
  auto& victim = net.add("ann");
  net.tick(10);
  for (int i = 0; i < 60000; ++i) {
    gsf::Bytes junk(rng() % 40);
    for (auto& b : junk) b = static_cast<uint8_t>(rng());
    if (!junk.empty()) junk[0] = static_cast<uint8_t>(rng() % 11);
    const gsf::ConnectionId id = 1000 + static_cast<gsf::ConnectionId>(i);
    net.host->connected(id);
    net.host->receive(id, gsf::Channel::Reliable, junk);
    net.host->disconnected(id);
    if (victim.connection) net.host->receive(victim.connection, static_cast<gsf::Channel>(rng() % 2), junk);

    Factory w;
    if (i % 20 == 0) {
      Client c(w, "x", [](gsf::Channel, gsf::ByteView) {});
      c.connected();
      for (int k = 0; k < 5; ++k) c.receive(static_cast<gsf::Channel>(rng() % 2), junk);
      c.advance(10);
    }
    net.packets.clear();
  }
}

// Five players building, breaking and dropping out at random for ten minutes.
static void soak() {
  SimNet net({}, 3, 30);
  for (int i = 0; i < 4; ++i) net.add("p" + std::to_string(i));
  std::mt19937 rng(2024);
  for (int t = 0; t < 12000; ++t) {
    for (auto& p : net.peers) {
      if (p->connection == 0) {
        if (rng() % 100 == 0) net.link(*p);
        continue;
      }
      p->client->setPosition({t, t, 0});
      if (rng() % 1500 == 0) {
        net.cut(*p);
        continue;
      }
      if (rng() % 20 != 0) continue;
      const int x = static_cast<int>(rng() % 128), y = static_cast<int>(rng() % 128);
      p->client->submit(rng() % 5 == 0 ? Factory::remove(x, y)
                                       : Factory::build(x, y, static_cast<Kind>(1 + rng() % 4),
                                                        static_cast<Dir>(rng() % 4)));
    }
    net.tick();
  }
  for (auto& p : net.peers) {
    if (p->connection == 0) net.link(*p);
  }
  net.tick(200);
  net.settle();
  for (auto& p : net.peers) {
    CHECK(p->client->state() == Client::State::Playing);
    CHECK(p->client->stats().desyncedRegions == 0);
    CHECK(SimNet::same(p->world, net.peers[0]->world));
  }
  const auto& s = net.host->stats();
  std::printf("    %.0f bytes/s sent per client, %llu replays, %llu snapshots\n",
              static_cast<double>(s.reliableBytes + s.unreliableBytes) / (12000.0 / 20) / 4,
              static_cast<unsigned long long>(s.replays), static_cast<unsigned long long>(s.snapshots));
}

int main() {
  RUN(clients_match_the_host);
  RUN(short_break_is_replayed_not_resent);
  RUN(long_break_gets_a_snapshot);
  RUN(commands_in_flight_during_a_break_run_exactly_once);
  RUN(damage_is_repaired_by_region);
  RUN(constant_damage_falls_back_to_a_snapshot);
  RUN(large_replays_are_split);
  RUN(session_limits_are_enforced);
  RUN(a_new_link_replaces_a_dead_one);
  RUN(positions_and_roster_reach_others);
  RUN(closing_ends_the_session_and_the_save_restores_it);
  RUN(random_bytes_never_crash_either_side);
  RUN(soak);
}

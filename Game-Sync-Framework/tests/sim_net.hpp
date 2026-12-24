// A host and its clients joined by a simulated network with delay and loss.
#pragma once
#include <deque>
#include <memory>
#include <random>

#include "../games/factory/factory.hpp"
#include "check.hpp"
#include "gsf/client.hpp"
#include "gsf/host.hpp"

struct SimNet {
  struct Packet {
    uint64_t due;
    gsf::ConnectionId connection;
    bool toHost;
    gsf::Channel channel;
    gsf::Bytes data;
  };
  struct Peer {
    factory::Factory world;
    std::unique_ptr<gsf::Client> client;
    gsf::ConnectionId connection = 0;
  };

  explicit SimNet(gsf::HostConfig config = {}, uint64_t delayTicks = 2, int lossPercent = 20)
      : delay(delayTicks), loss(lossPercent) {
    host = std::make_unique<gsf::Host>(
        world, config, "host",
        [this](gsf::ConnectionId c, gsf::Channel ch, gsf::ByteView d) { push(c, false, ch, d); },
        [this](gsf::ConnectionId c) { dropped.push_back(c); },
        [this] {
          gsf::SessionToken t;
          for (auto& b : t) b = static_cast<uint8_t>(rng());
          return t;
        });
  }

  Peer& add(const std::string& name) {
    peers.push_back(std::make_unique<Peer>());
    Peer& p = *peers.back();
    p.client = std::make_unique<gsf::Client>(
        p.world, name, [this, &p](gsf::Channel ch, gsf::ByteView d) { push(p.connection, true, ch, d); });
    link(p);
    return p;
  }

  void link(Peer& p) {
    p.connection = ++lastConnection;
    host->connected(p.connection);
    p.client->connected();
  }

  // Drops the link and everything still travelling over it.
  void cut(Peer& p) {
    std::erase_if(packets, [&](const Packet& k) { return k.connection == p.connection; });
    host->disconnected(p.connection);
    p.client->disconnected();
    p.connection = 0;
  }

  void push(gsf::ConnectionId c, bool toHost, gsf::Channel ch, gsf::ByteView d) {
    if (ch == gsf::Channel::Unreliable && static_cast<int>(rng() % 100) < loss) return;
    packets.push_back({now + delay, c, toHost, ch, gsf::Bytes(d.begin(), d.end())});
  }

  void tick(int n = 1) {
    for (int i = 0; i < n; ++i) {
      ++now;
      while (!packets.empty() && packets.front().due <= now) {
        const Packet k = std::move(packets.front());
        packets.pop_front();
        if (k.toHost) host->receive(k.connection, k.channel, k.data);
        else
          for (auto& p : peers) {
            if (p->connection == k.connection) p->client->receive(k.channel, k.data);
          }
      }
      host->step();
      for (auto& p : peers) p->client->update();
    }
  }

  // Runs every client up to the host's current tick.
  void settle() {
    tick(static_cast<int>(delay) * 2 + 60);
    // Stop the clock, deliver what is in flight, and run it.
    for (const auto& k : packets) {
      if (k.toHost) continue;
      for (auto& p : peers) {
        if (p->connection == k.connection) p->client->receive(k.channel, k.data);
      }
    }
    packets.clear();
    for (auto& p : peers) p->client->advance(UINT64_MAX);
  }

  // Compares a client with a separate copy of the truth at the same tick.
  static bool same(const gsf::World& a, const gsf::World& b) {
    for (uint32_t i = 0; i < a.regionCount(); ++i) {
      if (a.hashRegion(i) != b.hashRegion(i)) return false;
    }
    return true;
  }

  std::mt19937 rng{12345};
  uint64_t now = 0;
  uint64_t delay;
  int loss;
  factory::Factory world;
  std::unique_ptr<gsf::Host> host;
  std::vector<std::unique_ptr<Peer>> peers;
  std::deque<Packet> packets;
  std::vector<gsf::ConnectionId> dropped;
  gsf::ConnectionId lastConnection = 0;
};

// miner -> belts -> assembler -> belts -> chest, along one row from x0.
inline std::vector<gsf::Bytes> productionLine(int x0, int y, int belts) {
  using namespace factory;
  std::vector<gsf::Bytes> c;
  int x = x0;
  c.push_back(Factory::build(x++, y, Kind::Miner, Dir::East));
  for (int i = 0; i < belts; ++i) c.push_back(Factory::build(x++, y, Kind::Belt, Dir::East));
  c.push_back(Factory::build(x++, y, Kind::Assembler, Dir::East));
  for (int i = 0; i < belts; ++i) c.push_back(Factory::build(x++, y, Kind::Belt, Dir::East));
  c.push_back(Factory::build(x, y, Kind::Chest, Dir::East));
  return c;
}

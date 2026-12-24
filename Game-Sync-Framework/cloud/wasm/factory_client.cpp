// The factory game and its sync client, as called by public/core.js. Bytes and
// text pass through one shared buffer. Each WebAssembly instance is one player.
#include <algorithm>
#include <optional>

#include "../../games/factory/factory.hpp"
#include "gsf/client.hpp"

#define EXPORT(name) extern "C" __attribute__((export_name(#name)))
__attribute__((import_module("gsf"), import_name("send"))) extern "C" void gsf_send(uint32_t channel, const uint8_t* data, uint32_t size);

namespace {
using factory::Factory;

Factory world;
std::optional<gsf::Client> client;
gsf::Bytes buffer;

uint32_t output(gsf::Bytes bytes) {
  buffer = std::move(bytes);
  return static_cast<uint32_t>(buffer.size());
}
}  // namespace

EXPORT(gsf_buffer) uint8_t* gsf_buffer(uint32_t size) {
  buffer.resize(size);
  return buffer.data();
}
EXPORT(gsf_output) const uint8_t* gsf_output() { return buffer.data(); }

// The player's name must be in the buffer.
EXPORT(gsf_create) void gsf_create() {
  client.emplace(world, std::string(buffer.begin(), buffer.end()), [](gsf::Channel channel, gsf::ByteView message) {
    gsf_send(static_cast<uint32_t>(channel), message.data(), static_cast<uint32_t>(message.size()));
  });
}
EXPORT(gsf_connected) void gsf_connected() { client->connected(); }
EXPORT(gsf_disconnected) void gsf_disconnected() { client->disconnected(); }
EXPORT(gsf_receive) void gsf_receive(uint32_t channel) {
  const gsf::Bytes message = std::move(buffer);
  buffer.clear();
  client->receive(channel == 0 ? gsf::Channel::Reliable : gsf::Channel::Unreliable, message);
}
EXPORT(gsf_update) void gsf_update() { client->update(); }

EXPORT(gsf_state) uint32_t gsf_state() { return static_cast<uint32_t>(client->state()); }
EXPORT(gsf_refusal) uint32_t gsf_refusal() { return static_cast<uint32_t>(client->refusal()); }
EXPORT(gsf_tick) double gsf_tick() { return static_cast<double>(client->tick()); }
EXPORT(gsf_ticks_per_second) uint32_t gsf_ticks_per_second() { return client->ticksPerSecond(); }
EXPORT(gsf_player_id) uint32_t gsf_player_id() { return client->playerId(); }
EXPORT(gsf_desyncs) uint32_t gsf_desyncs() { return static_cast<uint32_t>(client->stats().desyncedRegions); }
EXPORT(gsf_replays) uint32_t gsf_replays() { return static_cast<uint32_t>(client->stats().replays); }
EXPORT(gsf_world_hash) uint32_t gsf_world_hash() {
  gsf::Writer w;
  for (uint32_t i = 0; i < world.regionCount(); ++i) w.u32(world.hashRegion(i));
  return gsf::hashBytes(w.bytes());
}

EXPORT(gsf_player_count) uint32_t gsf_player_count() { return static_cast<uint32_t>(client->players().size()); }
EXPORT(gsf_player) uint32_t gsf_player(uint32_t i) { return client->players()[i].id; }
EXPORT(gsf_player_online) int gsf_player_online(uint32_t i) { return client->players()[i].connected; }
EXPORT(gsf_player_x) int gsf_player_x(uint32_t player, int blend) { return client->position(player, blend).x; }
EXPORT(gsf_player_y) int gsf_player_y(uint32_t player, int blend) { return client->position(player, blend).y; }
EXPORT(gsf_set_position) void gsf_set_position(int x, int y) { client->setPosition({x, y, 0}); }

EXPORT(factory_build) void factory_build(int x, int y, uint32_t kind, uint32_t dir) {
  client->submit(Factory::build(x, y, static_cast<factory::Kind>(kind), static_cast<factory::Dir>(dir)));
}
EXPORT(factory_remove) void factory_remove(int x, int y) { client->submit(Factory::remove(x, y)); }
EXPORT(factory_size) int factory_size() { return Factory::kSize; }
EXPORT(factory_stock) uint32_t factory_stock(int x, int y, uint32_t item) { return world.at(x, y).stock[item & 1]; }

// These return a size and leave the data at gsf_output().
EXPORT(gsf_player_name) uint32_t gsf_player_name(uint32_t i) {
  const std::string& name = client->players()[i].name;
  return output({name.begin(), name.end()});
}
EXPORT(gsf_close_reason) uint32_t gsf_close_reason() {
  const std::string& why = client->closeReason();
  return output({why.begin(), why.end()});
}
// 12 bytes per tile: kind, direction, progress (0 to 255), number of belt
// items, then position and item for each of up to four belt items.
EXPORT(factory_tiles) uint32_t factory_tiles() {
  gsf::Bytes out;
  out.reserve(static_cast<size_t>(Factory::kSize) * Factory::kSize * 12);
  for (int y = 0; y < Factory::kSize; ++y) {
    for (int x = 0; x < Factory::kSize; ++x) {
      const factory::Tile& t = world.at(x, y);
      const uint32_t goal = t.kind == factory::Kind::Assembler ? Factory::kAssembleTicks : Factory::kMineTicks;
      out.push_back(static_cast<uint8_t>(t.kind));
      out.push_back(static_cast<uint8_t>(t.dir));
      out.push_back(static_cast<uint8_t>(std::min<uint32_t>(255, t.progress * 255u / goal)));
      out.push_back(t.beltCount);
      for (const factory::BeltItem& item : t.belt) {
        out.push_back(item.pos);
        out.push_back(static_cast<uint8_t>(item.item));
      }
    }
  }
  return output(std::move(out));
}

// The standard library refers to these even with exceptions turned off.
extern "C" void* __cxa_allocate_exception(size_t) { __builtin_trap(); }
extern "C" void __cxa_throw(void*, void*, void (*)(void*)) { __builtin_trap(); }

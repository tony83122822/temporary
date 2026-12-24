// The functions the Match Durable Object calls. Text and bytes pass through
// one shared buffer. Each WebAssembly instance holds one game.
#include <algorithm>

#include "../../games/cards/cards.hpp"

#define EXPORT(name) extern "C" __attribute__((export_name(#name)))

namespace {
cards::CrazyEights game;  // change this line to host a different TurnGame
gsf::Bytes buffer;

gsf::ByteView input(uint32_t size) { return gsf::ByteView(buffer).first(std::min<size_t>(size, buffer.size())); }
}  // namespace

EXPORT(gsf_buffer) uint8_t* gsf_buffer(uint32_t size) {
  buffer.resize(size);
  return buffer.data();
}
EXPORT(gsf_output) const uint8_t* gsf_output() { return buffer.data(); }

EXPORT(gsf_min_players) uint32_t gsf_min_players() { return game.minPlayers(); }
EXPORT(gsf_max_players) uint32_t gsf_max_players() { return game.maxPlayers(); }
EXPORT(gsf_start) int gsf_start(uint32_t players, uint32_t size) { return game.start(players, input(size)); }
EXPORT(gsf_load) int gsf_load(uint32_t size) { return game.readState(input(size)); }
EXPORT(gsf_act) int gsf_act(uint32_t seat, uint32_t size) {
  const gsf::ByteView in = input(size);
  return game.act(seat, {reinterpret_cast<const char*>(in.data()), in.size()});
}
EXPORT(gsf_finished) int gsf_finished() { return game.finished(); }

// These two return a size and leave the data at gsf_output().
EXPORT(gsf_state) uint32_t gsf_state() {
  gsf::Writer w;
  game.writeState(w);
  buffer = w.take();
  return static_cast<uint32_t>(buffer.size());
}
EXPORT(gsf_view) uint32_t gsf_view(uint32_t seat) {
  const std::string text = game.view(seat);
  buffer.assign(text.begin(), text.end());
  return static_cast<uint32_t>(buffer.size());
}

// The standard library refers to these even with exceptions turned off.
extern "C" void* __cxa_allocate_exception(size_t) { __builtin_trap(); }
extern "C" void __cxa_throw(void*, void*, void (*)(void*)) { __builtin_trap(); }

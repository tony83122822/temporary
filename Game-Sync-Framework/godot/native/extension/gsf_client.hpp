// Godot's view of one player: the framework's Client and its copy of the
// factory world. It knows nothing about sockets; the script moves the bytes.
#pragma once
#include <memory>

#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/variant/array.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/string.hpp>
#include <godot_cpp/variant/vector2.hpp>

#include "factory.hpp"
#include "gsf/client.hpp"

class GsfClient : public godot::RefCounted {
  GDCLASS(GsfClient, godot::RefCounted)

 public:
  // Same order as gsf::Client::State.
  enum { STATE_OFFLINE, STATE_JOINING, STATE_PLAYING, STATE_REFUSED, STATE_CLOSED };

  void setup(const godot::String& name);
  void link_opened();
  void link_closed();
  void receive(int channel, const godot::PackedByteArray& data);
  void update();

  void build(int x, int y, int kind, int dir);
  void remove(int x, int y);
  void set_position(const godot::Vector2& tiles);
  godot::Vector2 get_position(int player) const;

  int get_state() const;
  int get_refusal() const;
  godot::String get_close_reason() const;
  int get_player_id() const;
  int get_ticks_per_second() const;
  int64_t get_tick() const;
  int64_t get_backlog() const;
  godot::Array get_players() const;
  godot::Dictionary get_stats() const;
  godot::Array get_tiles() const;

  // Damages the local copy on purpose, to show the desync repair working.
  void debug_corrupt(int x, int y);

 protected:
  static void _bind_methods();

 private:
  factory::Factory world_;
  std::unique_ptr<gsf::Client> client_;
};

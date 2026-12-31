// Godot's handle on the framework's turn-based games. Only the player who hosts
// a room needs one: it is the referee, and its state holds every hidden card.
#pragma once
#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/string.hpp>
#include <memory>

#include "gsf/turn_game.hpp"

class GsfTurnGame : public godot::RefCounted {
  GDCLASS(GsfTurnGame, godot::RefCounted)

 public:
  // Names: "crazy_eights", "goofspiel". Returns false for any other.
  bool setup(const godot::String& name);
  int get_min_players() const;
  int get_max_players() const;
  // The seed is 16 secret random bytes.
  bool start(int players, const godot::PackedByteArray& seed);
  bool act(int seat, const godot::String& action);
  bool is_finished() const;
  // What one seat may see, as JSON. Empty before the game starts.
  godot::String view(int seat) const;

 protected:
  static void _bind_methods();

 private:
  std::unique_ptr<gsf::TurnGame> game_;
  int players_ = 0;
};

#include "gsf_turn_game.hpp"

#include <godot_cpp/core/class_db.hpp>
#include <string>

#include "cards.hpp"
#include "goofspiel.hpp"

using namespace godot;

// A new game is a gsf::TurnGame subclass and one line here.
bool GsfTurnGame::setup(const String& name) {
  players_ = 0;
  if (name == "crazy_eights") {
    game_ = std::make_unique<cards::CrazyEights>();
  } else if (name == "goofspiel") {
    game_ = std::make_unique<goofspiel::Goofspiel>();
  } else {
    game_.reset();
  }
  return game_ != nullptr;
}

int GsfTurnGame::get_min_players() const { return game_ ? static_cast<int>(game_->minPlayers()) : 0; }
int GsfTurnGame::get_max_players() const { return game_ ? static_cast<int>(game_->maxPlayers()) : 0; }

bool GsfTurnGame::start(int players, const PackedByteArray& seed) {
  if (!game_ || players < 0) return false;
  if (!game_->start(static_cast<uint32_t>(players), {seed.ptr(), static_cast<size_t>(seed.size())})) return false;
  players_ = players;
  return true;
}

bool GsfTurnGame::act(int seat, const String& action) {
  if (players_ == 0 || seat < 0 || seat >= players_) return false;
  const CharString utf8 = action.utf8();
  return game_->act(static_cast<uint32_t>(seat), {utf8.get_data(), static_cast<size_t>(utf8.length())});
}

bool GsfTurnGame::is_finished() const { return players_ > 0 && game_->finished(); }

String GsfTurnGame::view(int seat) const {
  if (players_ == 0 || seat < 0 || seat >= players_) return String();
  const std::string text = game_->view(static_cast<uint32_t>(seat));
  return String::utf8(text.data(), static_cast<int>(text.size()));
}

void GsfTurnGame::_bind_methods() {
  ClassDB::bind_method(D_METHOD("setup", "name"), &GsfTurnGame::setup);
  ClassDB::bind_method(D_METHOD("get_min_players"), &GsfTurnGame::get_min_players);
  ClassDB::bind_method(D_METHOD("get_max_players"), &GsfTurnGame::get_max_players);
  ClassDB::bind_method(D_METHOD("start", "players", "seed"), &GsfTurnGame::start);
  ClassDB::bind_method(D_METHOD("act", "seat", "action"), &GsfTurnGame::act);
  ClassDB::bind_method(D_METHOD("is_finished"), &GsfTurnGame::is_finished);
  ClassDB::bind_method(D_METHOD("view", "seat"), &GsfTurnGame::view);
}

#include "gsf_client.hpp"

#include <cstring>

#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>

using namespace godot;

namespace {
bool inside(int x, int y) {
  return x >= 0 && y >= 0 && x < factory::Factory::kSize && y < factory::Factory::kSize;
}
}  // namespace

void GsfClient::setup(const String& name) {
  const CharString utf8 = name.utf8();
  client_ = std::make_unique<gsf::Client>(
      world_, std::string(utf8.get_data()), [this](gsf::Channel channel, gsf::ByteView data) {
        PackedByteArray bytes;
        bytes.resize(static_cast<int64_t>(data.size()));
        if (!data.empty()) std::memcpy(bytes.ptrw(), data.data(), data.size());
        emit_signal("outgoing", static_cast<int>(channel), bytes);
      });
}

void GsfClient::link_opened() {
  ERR_FAIL_COND(!client_);
  client_->connected();
}

void GsfClient::link_closed() {
  ERR_FAIL_COND(!client_);
  client_->disconnected();
}

void GsfClient::receive(int channel, const PackedByteArray& data) {
  ERR_FAIL_COND(!client_);
  client_->receive(channel == 0 ? gsf::Channel::Reliable : gsf::Channel::Unreliable,
                   {data.ptr(), static_cast<size_t>(data.size())});
}

void GsfClient::update() {
  ERR_FAIL_COND(!client_);
  client_->update();
}

void GsfClient::build(int x, int y, int kind, int dir) {
  ERR_FAIL_COND(!client_);
  client_->submit(factory::Factory::build(x, y, static_cast<factory::Kind>(kind), static_cast<factory::Dir>(dir)));
}

void GsfClient::remove(int x, int y) {
  ERR_FAIL_COND(!client_);
  client_->submit(factory::Factory::remove(x, y));
}

void GsfClient::set_position(const Vector2& tiles) {
  ERR_FAIL_COND(!client_);
  client_->setPosition({static_cast<int32_t>(tiles.x * 256), static_cast<int32_t>(tiles.y * 256), 0});
}

Vector2 GsfClient::get_position(int player) const {
  ERR_FAIL_COND_V(!client_, Vector2());
  const gsf::PlayerPosition p = client_->position(static_cast<gsf::PlayerId>(player));
  return Vector2(p.x / 256.0f, p.y / 256.0f);
}

int GsfClient::get_state() const { return client_ ? static_cast<int>(client_->state()) : STATE_OFFLINE; }
int GsfClient::get_refusal() const { return client_ ? static_cast<int>(client_->refusal()) : 0; }
String GsfClient::get_close_reason() const {
  return client_ ? String::utf8(client_->closeReason().c_str()) : String();
}
int GsfClient::get_player_id() const { return client_ ? static_cast<int>(client_->playerId()) : 0; }
int GsfClient::get_ticks_per_second() const { return client_ ? static_cast<int>(client_->ticksPerSecond()) : 20; }
int64_t GsfClient::get_tick() const { return client_ ? static_cast<int64_t>(client_->tick()) : 0; }
int64_t GsfClient::get_backlog() const { return client_ ? static_cast<int64_t>(client_->backlog()) : 0; }

Array GsfClient::get_players() const {
  Array list;
  if (!client_) return list;
  for (const gsf::PlayerInfo& p : client_->players()) {
    if (p.id == 1) continue;  // the dedicated server's unused local seat
    Dictionary entry;
    entry["id"] = static_cast<int>(p.id);
    entry["name"] = String::utf8(p.name.c_str());
    entry["connected"] = p.connected;
    list.push_back(entry);
  }
  return list;
}

Dictionary GsfClient::get_stats() const {
  Dictionary out;
  if (!client_) return out;
  const gsf::ClientStats& s = client_->stats();
  out["snapshots"] = static_cast<int64_t>(s.snapshots);
  out["replays"] = static_cast<int64_t>(s.replays);
  out["desynced"] = static_cast<int64_t>(s.desyncedRegions);
  out["repaired"] = static_cast<int64_t>(s.repairedRegions);
  out["unconfirmed"] = static_cast<int64_t>(client_->unconfirmedCommands());
  return out;
}

Array GsfClient::get_tiles() const {
  Array list;
  for (int y = 0; y < factory::Factory::kSize; ++y) {
    for (int x = 0; x < factory::Factory::kSize; ++x) {
      const factory::Tile& t = world_.at(x, y);
      if (t.kind == factory::Kind::Empty) continue;
      PackedInt32Array items;  // pairs of item type and position along the belt
      for (int i = 0; i < t.beltCount; ++i) {
        items.push_back(static_cast<int>(t.belt[i].item));
        items.push_back(t.belt[i].pos);
      }
      Dictionary tile;
      tile["x"] = x;
      tile["y"] = y;
      tile["kind"] = static_cast<int>(t.kind);
      tile["dir"] = static_cast<int>(t.dir);
      tile["items"] = items;
      tile["stock0"] = static_cast<int64_t>(t.stock[0]);
      tile["stock1"] = static_cast<int64_t>(t.stock[1]);
      list.push_back(tile);
    }
  }
  return list;
}

void GsfClient::debug_corrupt(int x, int y) {
  if (!inside(x, y)) return;
  factory::Tile& tile = world_.mutableAt(x, y);
  tile = factory::Tile{};
  tile.kind = factory::Kind::Chest;
}

void GsfClient::_bind_methods() {
  ClassDB::bind_method(D_METHOD("setup", "name"), &GsfClient::setup);
  ClassDB::bind_method(D_METHOD("link_opened"), &GsfClient::link_opened);
  ClassDB::bind_method(D_METHOD("link_closed"), &GsfClient::link_closed);
  ClassDB::bind_method(D_METHOD("receive", "channel", "data"), &GsfClient::receive);
  ClassDB::bind_method(D_METHOD("update"), &GsfClient::update);
  ClassDB::bind_method(D_METHOD("build", "x", "y", "kind", "dir"), &GsfClient::build);
  ClassDB::bind_method(D_METHOD("remove", "x", "y"), &GsfClient::remove);
  ClassDB::bind_method(D_METHOD("set_position", "tiles"), &GsfClient::set_position);
  ClassDB::bind_method(D_METHOD("get_position", "player"), &GsfClient::get_position);
  ClassDB::bind_method(D_METHOD("get_state"), &GsfClient::get_state);
  ClassDB::bind_method(D_METHOD("get_refusal"), &GsfClient::get_refusal);
  ClassDB::bind_method(D_METHOD("get_close_reason"), &GsfClient::get_close_reason);
  ClassDB::bind_method(D_METHOD("get_player_id"), &GsfClient::get_player_id);
  ClassDB::bind_method(D_METHOD("get_ticks_per_second"), &GsfClient::get_ticks_per_second);
  ClassDB::bind_method(D_METHOD("get_tick"), &GsfClient::get_tick);
  ClassDB::bind_method(D_METHOD("get_backlog"), &GsfClient::get_backlog);
  ClassDB::bind_method(D_METHOD("get_players"), &GsfClient::get_players);
  ClassDB::bind_method(D_METHOD("get_stats"), &GsfClient::get_stats);
  ClassDB::bind_method(D_METHOD("get_tiles"), &GsfClient::get_tiles);
  ClassDB::bind_method(D_METHOD("debug_corrupt", "x", "y"), &GsfClient::debug_corrupt);

  ADD_SIGNAL(MethodInfo("outgoing", PropertyInfo(Variant::INT, "channel"),
                        PropertyInfo(Variant::PACKED_BYTE_ARRAY, "data")));

  BIND_CONSTANT(STATE_OFFLINE);
  BIND_CONSTANT(STATE_JOINING);
  BIND_CONSTANT(STATE_PLAYING);
  BIND_CONSTANT(STATE_REFUSED);
  BIND_CONSTANT(STATE_CLOSED);
}

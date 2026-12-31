// Sample real-time game: miners, conveyor belts, assemblers and chests.
#pragma once
#include <array>
#include <vector>

#include "gsf/world.hpp"

namespace factory {

enum class Kind : uint8_t { Empty, Miner, Belt, Assembler, Chest };
enum class Dir : uint8_t { East, South, West, North };
enum class Item : uint8_t { Ore, Gear };

struct BeltItem {
  Item item = Item::Ore;
  uint8_t pos = 0;  // 0 = start of the tile, 255 = end
};

struct Tile {
  Kind kind = Kind::Empty;
  Dir dir = Dir::East;
  uint8_t beltCount = 0;
  std::array<BeltItem, 4> belt{};  // front item first
  uint16_t progress = 0;           // miner and assembler work done, in ticks
  std::array<uint32_t, 2> stock{};  // items held, indexed by Item
};

class Factory final : public gsf::World {
 public:
  static constexpr int kSize = 128;       // tiles per side
  static constexpr int kRegionSize = 16;  // tiles per region side
  static constexpr int kRegionsPerSide = kSize / kRegionSize;

  static constexpr uint16_t kMineTicks = 40;
  static constexpr uint16_t kAssembleTicks = 60;
  static constexpr uint32_t kOrePerGear = 2;
  static constexpr uint32_t kMaxInput = 8;
  static constexpr uint32_t kMaxOutput = 4;
  static constexpr int kBeltSpeed = 16;    // position units per tick
  static constexpr int kBeltSpacing = 64;  // minimum gap between items

  Factory() : tiles_(kSize * kSize) {}

  uint32_t typeId() const override { return 0x46414301; }  // "FAC", rules v1
  void apply(gsf::PlayerId player, gsf::ByteView command) override;
  void step(uint64_t tick) override;
  uint32_t regionCount() const override { return kRegionsPerSide * kRegionsPerSide; }
  void writeRegion(uint32_t region, gsf::Writer& out) const override;
  bool readRegion(uint32_t region, gsf::Reader& in) override;

  const Tile& at(int x, int y) const { return tiles_[index(x, y)]; }
  // Direct access for tests that need to damage the state on purpose.
  Tile& mutableAt(int x, int y) { return tiles_[index(x, y)]; }

  static gsf::Bytes build(int x, int y, Kind kind, Dir dir);
  static gsf::Bytes remove(int x, int y);

 private:
  static size_t index(int x, int y) { return static_cast<size_t>(y) * kSize + x; }
  Tile* front(int x, int y, Dir dir);
  static bool give(Tile& to, Item item);

  std::vector<Tile> tiles_;
};

}  // namespace factory

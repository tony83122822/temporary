#include "factory.hpp"

namespace factory {
namespace {
enum class Op : uint8_t { Build = 1, Remove = 2 };

int regionX(uint32_t region) {
  return static_cast<int>(region % Factory::kRegionsPerSide) * Factory::kRegionSize;
}
int regionY(uint32_t region) {
  return static_cast<int>(region / Factory::kRegionsPerSide) * Factory::kRegionSize;
}
}  // namespace

gsf::Bytes Factory::build(int x, int y, Kind kind, Dir dir) {
  gsf::Writer w;
  w.u8(static_cast<uint8_t>(Op::Build));
  w.uint(static_cast<uint64_t>(x));
  w.uint(static_cast<uint64_t>(y));
  w.u8(static_cast<uint8_t>(kind));
  w.u8(static_cast<uint8_t>(dir));
  return w.take();
}

gsf::Bytes Factory::remove(int x, int y) {
  gsf::Writer w;
  w.u8(static_cast<uint8_t>(Op::Remove));
  w.uint(static_cast<uint64_t>(x));
  w.uint(static_cast<uint64_t>(y));
  return w.take();
}

void Factory::apply(gsf::PlayerId, gsf::ByteView command) {
  gsf::Reader r(command);
  const auto op = static_cast<Op>(r.u8());
  const uint64_t x = r.uint();
  const uint64_t y = r.uint();
  if (!r.ok() || x >= kSize || y >= kSize) return;
  Tile& tile = tiles_[index(static_cast<int>(x), static_cast<int>(y))];

  if (op == Op::Build) {
    const uint8_t kind = r.u8();
    const uint8_t dir = r.u8();
    if (!r.done() || kind == 0 || kind > static_cast<uint8_t>(Kind::Chest) || dir > 3) return;
    if (tile.kind != Kind::Empty) return;
    tile = Tile{};
    tile.kind = static_cast<Kind>(kind);
    tile.dir = static_cast<Dir>(dir);
  } else if (op == Op::Remove && r.done()) {
    tile = Tile{};
  }
}

Tile* Factory::front(int x, int y, Dir dir) {
  switch (dir) {
    case Dir::East: ++x; break;
    case Dir::South: ++y; break;
    case Dir::West: --x; break;
    case Dir::North: --y; break;
  }
  if (x < 0 || y < 0 || x >= kSize || y >= kSize) return nullptr;
  return &tiles_[index(x, y)];
}

bool Factory::give(Tile& to, Item item) {
  switch (to.kind) {
    case Kind::Belt:
      if (to.beltCount == to.belt.size()) return false;
      if (to.beltCount > 0 && to.belt[to.beltCount - 1].pos < kBeltSpacing) return false;
      to.belt[to.beltCount++] = {item, 0};
      return true;
    case Kind::Assembler:
      if (item != Item::Ore || to.stock[0] >= kMaxInput) return false;
      ++to.stock[0];
      return true;
    case Kind::Chest:
      ++to.stock[static_cast<size_t>(item)];
      return true;
    default:
      return false;
  }
}

void Factory::step(uint64_t) {
  for (int y = 0; y < kSize; ++y) {
    for (int x = 0; x < kSize; ++x) {
      Tile& t = tiles_[index(x, y)];
      switch (t.kind) {
        case Kind::Miner:
          if (t.progress < kMineTicks) ++t.progress;
          if (t.progress == kMineTicks) {
            Tile* to = front(x, y, t.dir);
            if (to && give(*to, Item::Ore)) t.progress = 0;
          }
          break;
        case Kind::Belt: {
          int limit = 255;
          for (int i = 0; i < t.beltCount; ++i) {
            const int next = t.belt[i].pos + kBeltSpeed;
            const int pos = next < limit ? next : limit;
            if (pos > t.belt[i].pos) t.belt[i].pos = static_cast<uint8_t>(pos);
            limit = t.belt[i].pos - kBeltSpacing;
          }
          if (t.beltCount > 0 && t.belt[0].pos == 255) {
            Tile* to = front(x, y, t.dir);
            if (to && give(*to, t.belt[0].item)) {
              for (int i = 1; i < t.beltCount; ++i) t.belt[i - 1] = t.belt[i];
              t.belt[--t.beltCount] = {};
            }
          }
          break;
        }
        case Kind::Assembler:
          if (t.progress == 0 && t.stock[0] >= kOrePerGear && t.stock[1] < kMaxOutput) {
            t.stock[0] -= kOrePerGear;
            t.progress = 1;
          } else if (t.progress > 0 && ++t.progress > kAssembleTicks) {
            t.progress = 0;
            ++t.stock[1];
          }
          if (t.stock[1] > 0) {
            Tile* to = front(x, y, t.dir);
            if (to && to->kind != Kind::Assembler && give(*to, Item::Gear)) --t.stock[1];
          }
          break;
        default:
          break;
      }
    }
  }
}

// Region format: repeated [empty tiles to skip][tile], ended by a skip that
// reaches the end of the region. An empty region takes two bytes.
void Factory::writeRegion(uint32_t region, gsf::Writer& out) const {
  uint32_t skipped = 0;
  for (int i = 0; i < kRegionSize * kRegionSize; ++i) {
    const Tile& t = at(regionX(region) + i % kRegionSize, regionY(region) + i / kRegionSize);
    if (t.kind == Kind::Empty) {
      ++skipped;
      continue;
    }
    out.uint(skipped);
    skipped = 0;
    out.u8(static_cast<uint8_t>(static_cast<uint8_t>(t.kind) | (static_cast<uint8_t>(t.dir) << 4)));
    switch (t.kind) {
      case Kind::Miner:
        out.uint(t.progress);
        break;
      case Kind::Belt:
        out.u8(t.beltCount);
        for (int k = 0; k < t.beltCount; ++k) {
          out.u8(static_cast<uint8_t>(t.belt[k].item));
          out.u8(t.belt[k].pos);
        }
        break;
      case Kind::Assembler:
        out.uint(t.progress);
        [[fallthrough]];
      default:
        out.uint(t.stock[0]);
        out.uint(t.stock[1]);
        break;
    }
  }
  out.uint(skipped);
}

bool Factory::readRegion(uint32_t region, gsf::Reader& in) {
  constexpr int kTiles = kRegionSize * kRegionSize;
  std::array<Tile, kTiles> fresh{};
  int i = 0;
  for (;;) {
    const uint64_t skip = in.uint();
    if (!in.ok() || skip > static_cast<uint64_t>(kTiles - i)) return false;
    i += static_cast<int>(skip);
    if (i == kTiles) break;
    Tile& t = fresh[static_cast<size_t>(i++)];
    const uint8_t head = in.u8();
    if ((head & 15) == 0 || (head & 15) > static_cast<uint8_t>(Kind::Chest) || (head >> 4) > 3) return false;
    t.kind = static_cast<Kind>(head & 15);
    t.dir = static_cast<Dir>(head >> 4);
    if (t.kind == Kind::Belt) {
      t.beltCount = in.u8();
      if (t.beltCount > t.belt.size()) return false;
      for (int k = 0; k < t.beltCount; ++k) {
        const uint8_t item = in.u8();
        if (item > 1) return false;
        t.belt[k] = {static_cast<Item>(item), in.u8()};
      }
    } else {
      if (t.kind != Kind::Chest) {
        const uint64_t progress = in.uint();
        if (progress > kAssembleTicks) return false;
        t.progress = static_cast<uint16_t>(progress);
      }
      if (t.kind != Kind::Miner) {
        for (uint32_t& s : t.stock) {
          const uint64_t v = in.uint();
          if (v > UINT32_MAX) return false;
          s = static_cast<uint32_t>(v);
        }
      }
    }
  }
  if (!in.ok()) return false;
  for (int k = 0; k < kTiles; ++k) {
    tiles_[index(regionX(region) + k % kRegionSize, regionY(region) + k / kRegionSize)] =
        fresh[static_cast<size_t>(k)];
  }
  return true;
}

}  // namespace factory

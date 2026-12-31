#include "goofspiel.hpp"

#include <algorithm>
#include <utility>

namespace goofspiel {
namespace {
constexpr std::string_view kRanks = "A23456789TJQK";
constexpr std::string_view kSuits = "CHS";  // one per seat; diamonds are prizes
constexpr uint32_t kCards = 13;

std::string card(int32_t rank, char suit) {
  if (rank < 0) return "";
  return {kRanks[static_cast<size_t>(rank)], suit};
}
}  // namespace

bool Goofspiel::start(uint32_t players, gsf::ByteView seed) {
  if (players < minPlayers() || players > maxPlayers() || seed.size() != 16) return false;
  *this = Goofspiel{};
  for (uint32_t r = 0; r < kCards; ++r) prizes_.push_back(static_cast<uint8_t>(r));
  hands_.assign(players, prizes_);
  bids_.assign(players, -1);
  scores_.assign(players, 0);

  // Only the order of the prizes is random, so it is drawn here once.
  gsf::Reader r(seed);
  uint64_t x = (static_cast<uint64_t>(r.u32()) << 32 | r.u32()) ^ (static_cast<uint64_t>(r.u32()) << 32 | r.u32());
  for (size_t i = prizes_.size(); i > 1; --i) {
    x += 0x9e3779b97f4a7c15ull;  // splitmix64
    uint64_t z = x;
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ull;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebull;
    std::swap(prizes_[i - 1], prizes_[(z ^ (z >> 31)) % i]);
  }
  return true;
}

uint32_t Goofspiel::prizeValue() const { return prizes_.empty() ? 0 : prizes_.back() + 1u; }

bool Goofspiel::act(uint32_t seat, std::string_view action) {
  if (hands_.empty() || finished() || seat >= hands_.size() || bids_[seat] >= 0) return false;
  if (action.size() != 6 || !action.starts_with("bid ") || action[5] != kSuits[seat]) return false;
  const size_t rank = kRanks.find(action[4]);
  auto& hand = hands_[seat];
  const auto held = std::find(hand.begin(), hand.end(), static_cast<uint8_t>(rank));
  if (rank == std::string_view::npos || held == hand.end()) return false;

  hand.erase(held);
  bids_[seat] = static_cast<int32_t>(rank);
  if (std::none_of(bids_.begin(), bids_.end(), [](int32_t b) { return b < 0; })) resolve();
  return true;
}

void Goofspiel::resolve() {
  lastWinner_ = -1;
  int32_t best = -1;
  for (size_t seat = 0; seat < bids_.size(); ++seat) {
    if (bids_[seat] > best && std::count(bids_.begin(), bids_.end(), bids_[seat]) == 1) {
      best = bids_[seat];
      lastWinner_ = static_cast<int32_t>(seat);
    }
  }
  lastPrize_ = prizes_.back();
  if (lastWinner_ >= 0) scores_[static_cast<size_t>(lastWinner_)] += prizeValue();
  prizes_.pop_back();
  lastBids_ = bids_;
  bids_.assign(bids_.size(), -1);
  if (prizes_.empty()) {
    const auto top = std::max_element(scores_.begin(), scores_.end());
    winner_ = std::count(scores_.begin(), scores_.end(), *top) == 1 ? static_cast<int32_t>(top - scores_.begin()) : kDraw;
  }
}

void Goofspiel::writeState(gsf::Writer& out) const {
  out.u8(1);  // format version
  out.uint(hands_.size());
  for (const auto& hand : hands_) out.blob(hand);
  out.blob(prizes_);
  for (const int32_t bid : bids_) out.sint(bid);
  for (const uint32_t score : scores_) out.uint(score);
  out.uint(lastBids_.size());
  for (const int32_t bid : lastBids_) out.sint(bid);
  out.sint(lastPrize_);
  out.sint(lastWinner_);
  out.sint(winner_);
}

bool Goofspiel::readState(gsf::ByteView in) {
  gsf::Reader r(in);
  Goofspiel g;
  if (r.u8() != 1) return false;
  const uint64_t players = r.uint();
  if (!r.ok() || players < minPlayers() || players > maxPlayers()) return false;

  const auto readRanks = [&](std::vector<uint8_t>& to) {
    for (const uint8_t rank : r.blob(kCards)) {
      if (rank >= kCards || std::find(to.begin(), to.end(), rank) != to.end()) return r.fail();
      to.push_back(rank);
    }
  };
  const auto readBid = [&] {
    const int64_t v = r.sint();
    if (v < -1 || v >= kCards) r.fail();
    return static_cast<int32_t>(v);
  };
  g.hands_.resize(players);
  for (auto& hand : g.hands_) readRanks(hand);
  readRanks(g.prizes_);
  for (uint64_t i = 0; i < players; ++i) g.bids_.push_back(readBid());
  for (uint64_t i = 0; i < players; ++i) g.scores_.push_back(static_cast<uint32_t>(r.uint()));
  const uint64_t last = r.uint();
  if (!r.ok() || (last != 0 && last != players)) return false;
  for (uint64_t i = 0; i < last; ++i) g.lastBids_.push_back(readBid());
  g.lastPrize_ = readBid();
  const int64_t lastWinner = r.sint();
  const int64_t winner = r.sint();
  const auto seatOr = [&](int64_t v, int64_t lowest) { return v >= lowest && v < static_cast<int64_t>(players); };
  if (!r.done() || !seatOr(lastWinner, -1) || !seatOr(winner, kDraw)) return false;
  g.lastWinner_ = static_cast<int32_t>(lastWinner);
  g.winner_ = static_cast<int32_t>(winner);
  *this = std::move(g);
  return true;
}

std::string Goofspiel::view(uint32_t seat) const {
  const auto quoted = [](const std::string& s) { return '"' + s + '"'; };
  const auto list = [](size_t count, const auto& item) {
    std::string s = "[";
    for (size_t i = 0; i < count; ++i) s += (i > 0 ? "," : "") + item(i);
    return s + "]";
  };
  // "round" counts the one being played, so it stays at thirteen at the end.
  const uint32_t round = std::min<uint32_t>(kCards, kCards - static_cast<uint32_t>(prizes_.size()) + 1);
  return "{\"seat\":" + std::to_string(seat) + ",\"round\":" + std::to_string(round) +
         ",\"prize\":" + quoted(prizes_.empty() ? "" : card(prizes_.back(), 'D')) +
         ",\"deck\":" + std::to_string(prizes_.size()) +
         ",\"hand\":" + list(hands_[seat].size(), [&](size_t i) { return quoted(card(hands_[seat][i], kSuits[seat])); }) +
         ",\"mine\":" + quoted(card(bids_[seat], kSuits[seat])) +
         ",\"ready\":" + list(bids_.size(), [&](size_t i) { return std::string(bids_[i] >= 0 ? "true" : "false"); }) +
         ",\"scores\":" + list(scores_.size(), [&](size_t i) { return std::to_string(scores_[i]); }) +
         ",\"last\":{\"prize\":" + quoted(card(lastPrize_, 'D')) +
         ",\"bids\":" + list(lastBids_.size(), [&](size_t i) { return quoted(card(lastBids_[i], kSuits[i])); }) +
         ",\"winner\":" + std::to_string(lastWinner_) + "},\"winner\":" + std::to_string(winner_) + "}";
}

}  // namespace goofspiel

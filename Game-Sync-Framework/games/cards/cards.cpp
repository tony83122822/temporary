#include "cards.hpp"

#include <algorithm>
#include <utility>

namespace cards {
namespace {
constexpr std::string_view kRanks = "23456789TJQKA";
constexpr std::string_view kSuits = "CDHS";
constexpr uint8_t kEight = 6;

uint8_t rankOf(Card c) { return c / 4; }
uint8_t suitOf(Card c) { return c % 4; }

int parseCard(std::string_view text) {
  if (text.size() != 2) return -1;
  const size_t rank = kRanks.find(text[0]);
  const size_t suit = kSuits.find(text[1]);
  if (rank == std::string_view::npos || suit == std::string_view::npos) return -1;
  return static_cast<int>(rank * 4 + suit);
}
}  // namespace

std::string CrazyEights::name(Card card) { return {kRanks[rankOf(card)], kSuits[suitOf(card)]}; }

// xoshiro128**, with rejection so every card is equally likely.
uint32_t CrazyEights::random(uint32_t below) {
  const uint32_t limit = UINT32_MAX - UINT32_MAX % below;
  for (;;) {
    const auto rotl = [](uint32_t x, int k) { return (x << k) | (x >> (32 - k)); };
    const uint32_t result = rotl(rng_[1] * 5, 7) * 9;
    const uint32_t t = rng_[1] << 9;
    rng_[2] ^= rng_[0];
    rng_[3] ^= rng_[1];
    rng_[1] ^= rng_[2];
    rng_[0] ^= rng_[3];
    rng_[2] ^= t;
    rng_[3] = rotl(rng_[3], 11);
    if (result < limit) return result % below;
  }
}

void CrazyEights::shuffle(std::vector<Card>& cards) {
  for (size_t i = cards.size(); i > 1; --i) {
    std::swap(cards[i - 1], cards[random(static_cast<uint32_t>(i))]);
  }
}

bool CrazyEights::start(uint32_t players, gsf::ByteView seed) {
  if (players < minPlayers() || players > maxPlayers() || seed.size() != 16) return false;
  *this = CrazyEights{};
  gsf::Reader r(seed);
  for (uint32_t& word : rng_) word = r.u32();
  rng_[0] |= 1;  // the generator must not start at all zeros

  for (Card c = 0; c < 52; ++c) deck_.push_back(c);
  shuffle(deck_);
  hands_.resize(players);
  for (uint32_t i = 0; i < kHandSize; ++i) {
    for (auto& hand : hands_) {
      hand.push_back(deck_.back());
      deck_.pop_back();
    }
  }
  discard_.push_back(deck_.back());
  deck_.pop_back();
  suit_ = suitOf(discard_.back());
  return true;
}

bool CrazyEights::playable(Card card) const {
  return rankOf(card) == kEight || suitOf(card) == suit_ || rankOf(card) == rankOf(discard_.back());
}

bool CrazyEights::act(uint32_t seat, std::string_view action) {
  if (hands_.empty() || finished() || seat != turn_) return false;
  auto& hand = hands_[seat];

  if (action == "draw") {
    if (deck_.empty() && discard_.size() > 1) {
      const Card top = discard_.back();
      discard_.pop_back();
      deck_.swap(discard_);
      discard_.push_back(top);
      shuffle(deck_);
    }
    if (deck_.empty()) {
      ++passes_;
    } else {
      hand.push_back(deck_.back());
      deck_.pop_back();
      passes_ = 0;
    }
    endTurn();
    return true;
  }

  if (!action.starts_with("play ")) return false;
  action.remove_prefix(5);
  const int parsed = parseCard(action.substr(0, 2));
  if (parsed < 0) return false;
  const Card card = static_cast<Card>(parsed);
  uint8_t suit = suitOf(card);
  if (rankOf(card) == kEight) {
    if (action.size() != 4 || action[2] != ' ') return false;
    const size_t named = kSuits.find(action[3]);
    if (named == std::string_view::npos) return false;
    suit = static_cast<uint8_t>(named);
  } else if (action.size() != 2) {
    return false;
  }
  const auto held = std::find(hand.begin(), hand.end(), card);
  if (held == hand.end() || !playable(card)) return false;

  hand.erase(held);
  discard_.push_back(card);
  suit_ = suit;
  passes_ = 0;
  if (hand.empty()) winner_ = static_cast<int32_t>(seat);
  endTurn();
  return true;
}

void CrazyEights::endTurn() {
  if (!finished() && passes_ >= hands_.size()) {
    const auto smallest = std::min_element(hands_.begin(), hands_.end(),
                                           [](const auto& a, const auto& b) { return a.size() < b.size(); });
    winner_ = static_cast<int32_t>(smallest - hands_.begin());
  }
  if (!finished()) turn_ = (turn_ + 1) % static_cast<uint32_t>(hands_.size());
}

void CrazyEights::writeState(gsf::Writer& out) const {
  out.u8(1);  // format version
  for (const uint32_t word : rng_) out.u32(word);
  out.uint(hands_.size());
  for (const auto& hand : hands_) out.blob(hand);
  out.blob(deck_);
  out.blob(discard_);
  out.u8(suit_);
  out.uint(turn_);
  out.uint(passes_);
  out.sint(winner_);
}

bool CrazyEights::readState(gsf::ByteView in) {
  gsf::Reader r(in);
  CrazyEights g;
  if (r.u8() != 1) return false;
  for (uint32_t& word : g.rng_) word = r.u32();
  const uint64_t players = r.uint();
  if (!r.ok() || players < minPlayers() || players > maxPlayers()) return false;

  uint64_t seen = 0;  // each of the 52 cards must appear exactly once
  size_t count = 0;
  const auto readCards = [&](std::vector<Card>& to) {
    for (const uint8_t c : r.blob(52)) {
      if (c >= 52 || (seen >> c & 1)) return r.fail();
      seen |= 1ull << c;
      ++count;
      to.push_back(c);
    }
  };
  g.hands_.resize(players);
  for (auto& hand : g.hands_) readCards(hand);
  readCards(g.deck_);
  readCards(g.discard_);
  g.suit_ = r.u8();
  const uint64_t turn = r.uint();
  const uint64_t passes = r.uint();
  const int64_t winner = r.sint();
  if (!r.done() || count != 52 || g.discard_.empty() || g.suit_ > 3 || turn >= players || passes > players ||
      winner < -1 || winner >= static_cast<int64_t>(players)) {
    return false;
  }
  g.turn_ = static_cast<uint32_t>(turn);
  g.passes_ = static_cast<uint32_t>(passes);
  g.winner_ = static_cast<int32_t>(winner);
  *this = std::move(g);
  return true;
}

std::string CrazyEights::view(uint32_t seat) const {
  std::string s = "{\"seat\":" + std::to_string(seat) + ",\"turn\":" + std::to_string(turn_) + ",\"top\":\"" +
                  name(discard_.back()) + "\",\"suit\":\"" + kSuits[suit_] +
                  "\",\"deck\":" + std::to_string(deck_.size()) + ",\"hand\":[";
  for (size_t i = 0; i < hands_[seat].size(); ++i) {
    if (i > 0) s += ',';
    s += '"' + name(hands_[seat][i]) + '"';
  }
  s += "],\"counts\":[";
  for (size_t i = 0; i < hands_.size(); ++i) {
    if (i > 0) s += ',';
    s += std::to_string(hands_[i].size());
  }
  return s + "],\"winner\":" + std::to_string(winner_) + "}";
}

}  // namespace cards

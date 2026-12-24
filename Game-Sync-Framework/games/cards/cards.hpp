// Sample turn-based game: Crazy Eights for two to five players.
//
// Match the top card's rank or suit, or play an eight and name a suit.
// Actions: "play 7H", "play 8C S" (an eight, naming spades), "draw".
// Drawing ends the turn. The first empty hand wins. If the cards run out and
// everyone passes in a row, the smallest hand wins.
#pragma once
#include <array>
#include <vector>

#include "gsf/turn_game.hpp"

namespace cards {

using Card = uint8_t;  // rank * 4 + suit; rank 0 = two ... 12 = ace

class CrazyEights final : public gsf::TurnGame {
 public:
  static constexpr uint32_t kHandSize = 5;

  uint32_t minPlayers() const override { return 2; }
  uint32_t maxPlayers() const override { return 5; }
  bool start(uint32_t players, gsf::ByteView seed) override;
  bool act(uint32_t seat, std::string_view action) override;
  bool finished() const override { return winner_ >= 0; }
  void writeState(gsf::Writer& out) const override;
  bool readState(gsf::ByteView in) override;
  std::string view(uint32_t seat) const override;

  uint32_t turn() const { return turn_; }
  const std::vector<Card>& hand(uint32_t seat) const { return hands_[seat]; }
  bool playable(Card card) const;
  static std::string name(Card card);

 private:
  uint32_t random(uint32_t below);
  void shuffle(std::vector<Card>& cards);
  void endTurn();

  std::array<uint32_t, 4> rng_{};
  std::vector<std::vector<Card>> hands_;
  std::vector<Card> deck_;     // back is the next card drawn
  std::vector<Card> discard_;  // back is the top card
  uint8_t suit_ = 0;           // suit to match; differs from the top card after an eight
  uint32_t turn_ = 0;
  uint32_t passes_ = 0;  // draws in a row that found no card
  int32_t winner_ = -1;
};

}  // namespace cards

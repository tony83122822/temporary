// Sample game with simultaneous turns: Goofspiel for two or three players.
//
// Each player holds one suit. Every round a diamond is shown as the prize and
// everybody bids one card in secret. When all bids are in they are shown, and
// the highest bid that nobody else made takes the prize. A is 1, K is 13.
// Action: "bid 7H". The highest total after thirteen rounds wins.
#pragma once
#include <array>
#include <string>
#include <vector>

#include "gsf/turn_game.hpp"

namespace goofspiel {

class Goofspiel final : public gsf::TurnGame {
 public:
  static constexpr int32_t kDraw = -2;

  uint32_t minPlayers() const override { return 2; }
  uint32_t maxPlayers() const override { return 3; }
  bool start(uint32_t players, gsf::ByteView seed) override;
  bool act(uint32_t seat, std::string_view action) override;
  bool finished() const override { return winner_ != -1; }
  void writeState(gsf::Writer& out) const override;
  bool readState(gsf::ByteView in) override;
  std::string view(uint32_t seat) const override;

  uint32_t prizeValue() const;  // 0 once the game is over
  uint32_t score(uint32_t seat) const { return scores_[seat]; }

 private:
  void resolve();

  std::vector<std::vector<uint8_t>> hands_;  // ranks 0 (ace) to 12 (king)
  std::vector<uint8_t> prizes_;              // back is the prize on show
  std::vector<int32_t> bids_;                // -1 until that seat has bid
  std::vector<uint32_t> scores_;
  std::vector<int32_t> lastBids_;
  int32_t lastPrize_ = -1;
  int32_t lastWinner_ = -1;
  int32_t winner_ = -1;
};

}  // namespace goofspiel

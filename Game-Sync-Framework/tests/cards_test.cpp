#include "../games/cards/cards.hpp"

#include <random>

#include "check.hpp"

using cards::CrazyEights;

static gsf::Bytes seed(uint8_t n) {
  gsf::Bytes s(16, n);
  s[3] = 77;
  return s;
}

// Plays the first legal card, naming spades for an eight, or draws.
static std::string choose(const CrazyEights& g) {
  for (const cards::Card c : g.hand(g.turn())) {
    if (g.playable(c)) return "play " + CrazyEights::name(c) + (CrazyEights::name(c)[0] == '8' ? " S" : "");
  }
  return "draw";
}

static void games_always_finish() {
  for (int n = 0; n < 200; ++n) {
    CrazyEights g;
    CHECK(g.start(2 + static_cast<uint32_t>(n) % 4, seed(static_cast<uint8_t>(n))));
    int moves = 0;
    while (!g.finished()) {
      CHECK(g.act(g.turn(), choose(g)));
      CHECK(++moves < 5000);
    }
    CHECK(!g.act(g.turn(), "draw"));
  }
}

static void illegal_actions_change_nothing() {
  CrazyEights g;
  CHECK(!g.start(1, seed(1)));
  CHECK(!g.start(6, seed(1)));
  CHECK(!g.act(0, "draw"));
  CHECK(g.start(3, seed(1)));
  gsf::Writer before;
  g.writeState(before);
  for (const char* a : {"", "play", "play ", "play 1H", "play 7X", "play 7H extra", "Draw", "play 8C", "play 8C X"}) {
    CHECK(!g.act(0, a));
  }
  CHECK(!g.act(1, "draw"));  // not this seat's turn
  CHECK(!g.act(9, "draw"));
  CHECK(!g.act(0, "play " + CrazyEights::name(g.hand(1)[0]) + " S"));  // someone else's card
  gsf::Writer after;
  g.writeState(after);
  CHECK(before.bytes() == after.bytes());
}

static void saving_mid_game_changes_nothing() {
  CrazyEights a, b;
  CHECK(a.start(4, seed(9)));
  while (!a.finished()) {
    gsf::Writer w;
    a.writeState(w);
    CHECK(b.readState(w.bytes()));
    const std::string move = choose(a);
    CHECK(a.act(a.turn(), move));
    CHECK(b.act(b.turn(), move));
    for (uint32_t seat = 0; seat < 4; ++seat) CHECK(a.view(seat) == b.view(seat));
    CHECK(!b.readState(gsf::ByteView(w.bytes()).first(w.size() - 1)));
  }
}

static void a_view_shows_only_its_own_hand() {
  CrazyEights g;
  CHECK(g.start(5, seed(3)));
  for (uint32_t seat = 0; seat < 5; ++seat) {
    const std::string v = g.view(seat);
    for (uint32_t other = 0; other < 5; ++other) {
      for (const cards::Card c : g.hand(other)) {
        CHECK((v.find('"' + CrazyEights::name(c) + '"') != std::string::npos) == (other == seat));
      }
    }
  }
}

int main() {
  RUN(games_always_finish);
  RUN(illegal_actions_change_nothing);
  RUN(saving_mid_game_changes_nothing);
  RUN(a_view_shows_only_its_own_hand);
}

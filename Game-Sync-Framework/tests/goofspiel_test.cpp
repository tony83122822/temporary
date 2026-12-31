#include "../games/goofspiel/goofspiel.hpp"

#include "check.hpp"

using goofspiel::Goofspiel;

static gsf::Bytes seed(uint8_t n) {
  gsf::Bytes s(16, n);
  s[3] = 77;
  return s;
}

static bool has(const std::string& text, const std::string& part) { return text.find(part) != std::string::npos; }

static void seats_two_or_three() {
  Goofspiel g;
  CHECK(!g.start(1, seed(1)));
  CHECK(!g.start(4, seed(1)));
  CHECK(!g.act(0, "bid AC"));
  CHECK(g.start(3, seed(1)));
}

// A bid stays secret until every seat has bid, and cannot be changed.
static void bids_are_secret_until_all_are_in() {
  Goofspiel g;
  CHECK(g.start(2, seed(2)));
  CHECK(g.act(1, "bid KH"));  // any order within a round
  CHECK(!has(g.view(0), "KH"));
  CHECK(has(g.view(0), "\"ready\":[false,true]"));
  CHECK(has(g.view(1), "\"mine\":\"KH\""));
  CHECK(!g.act(1, "bid QH"));
  CHECK(g.act(0, "bid 2C"));
  CHECK(has(g.view(0), "\"bids\":[\"2C\",\"KH\"]"));
  CHECK(has(g.view(0), "\"round\":2"));
}

static void only_own_unused_cards_can_be_bid() {
  Goofspiel g;
  CHECK(g.start(2, seed(3)));
  gsf::Writer before;
  g.writeState(before);
  for (const char* a : {"", "bid", "bid ", "bid AH", "bid AD", "bid 1C", "bid AC x", "draw"}) CHECK(!g.act(0, a));
  CHECK(!g.act(2, "bid AC"));
  gsf::Writer after;
  g.writeState(after);
  CHECK(before.bytes() == after.bytes());
  CHECK(g.act(0, "bid AC"));
  CHECK(g.act(1, "bid AH"));
  CHECK(!g.act(0, "bid AC"));  // already spent
}

// The highest bid nobody else made takes the prize.
static void highest_unique_bid_wins() {
  Goofspiel g;
  CHECK(g.start(3, seed(4)));
  const uint32_t prize = g.prizeValue();
  CHECK(prize >= 1 && prize <= 13);
  CHECK(g.act(0, "bid KC"));
  CHECK(g.act(1, "bid KH"));
  CHECK(g.act(2, "bid 3S"));
  CHECK(g.score(0) == 0 && g.score(1) == 0 && g.score(2) == prize);
}

static void thirteen_rounds_end_the_game() {
  Goofspiel g;
  CHECK(g.start(2, seed(5)));
  uint32_t won = 0;
  for (const char rank : std::string_view("A23456789TJQK")) {
    CHECK(!g.finished());
    const uint32_t prize = g.prizeValue();
    CHECK(g.act(0, std::string("bid ") + rank + "C"));
    CHECK(g.act(1, std::string("bid ") + (rank == 'K' ? 'A' : "A23456789TJQK"[std::string_view("A23456789TJQK").find(rank) + 1]) + "H"));
    won += prize;
  }
  CHECK(g.finished());
  CHECK(won == 91);  // every prize from ace to king appeared once
  CHECK(g.score(0) + g.score(1) == 91);
  CHECK(!g.act(0, "bid AC"));
}

static void saving_mid_game_changes_nothing() {
  Goofspiel a, b;
  CHECK(a.start(2, seed(6)));
  CHECK(a.act(0, "bid 5C"));
  gsf::Writer w;
  a.writeState(w);
  CHECK(b.readState(w.bytes()));
  CHECK(a.act(1, "bid 9H"));
  CHECK(b.act(1, "bid 9H"));
  CHECK(a.view(0) == b.view(0) && a.view(1) == b.view(1));
  gsf::Bytes cut = w.bytes();
  cut.pop_back();
  CHECK(!b.readState(cut));
}

int main() {
  RUN(seats_two_or_three);
  RUN(bids_are_secret_until_all_are_in);
  RUN(only_own_unused_cards_can_be_bid);
  RUN(highest_unique_bid_wins);
  RUN(thirteen_rounds_end_the_game);
  RUN(saving_mid_game_changes_nothing);
}

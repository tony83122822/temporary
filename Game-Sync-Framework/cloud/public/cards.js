// Crazy Eights in a browser. The match runs in the cloud; this page shows the
// player's view and sends moves. The messages are described in src/match.ts.
import { hashText } from "./hash.js";
import { playerName, socketUrl } from "./player.js";

const $ = (id) => document.getElementById(id);
const SUITS = { C: "♣", D: "♦", H: "♥", S: "♠" };
const SUIT_NAMES = { C: "clubs", D: "diamonds", H: "hearts", S: "spades" };
const RANK_NAMES = { T: "10", J: "jack", Q: "queen", K: "king", A: "ace" };
const PING_MS = 50_000;
const MAX_TRIES = 8;

const match = new URLSearchParams(location.search).get("match") ?? "";
const storageKey = `seat-${match}`; // lets a reloaded page take its seat again

let socket = null;
let tries = 0;
let seat = -1;
let players = [];
let started = false;
let view = null;
let version = 0;
let chosenEight = null; // an eight waiting for its suit

function connect() {
  const ws = new WebSocket(socketUrl(`/matches/${encodeURIComponent(match)}`));
  socket = ws;
  ws.onopen = () => {
    send({ t: "join", name: playerName(), token: localStorage.getItem(storageKey) ?? undefined, have: view ? version : undefined });
  };
  ws.onmessage = (e) => {
    if (e.data !== "pong") receive(JSON.parse(e.data));
  };
  ws.onclose = (e) => {
    if (e.reason === "replaced") return void ($("link").textContent = "You opened this match somewhere else");
    if (e.reason === "match expired") return void ($("link").textContent = "This match has expired");
    if (++tries > MAX_TRIES) return void ($("link").textContent = "The match could not be reached. Reload the page to try again.");
    $("link").textContent = "Reconnecting…";
    setTimeout(connect, Math.min(20_000, 500 * 2 ** tries));
  };
}
function send(message) {
  if (socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify(message));
}
setInterval(() => socket.readyState === WebSocket.OPEN && socket.send("ping"), PING_MS);

function receive(m) {
  switch (m.t) {
    case "joined":
      tries = 0;
      seat = m.seat;
      players = m.players;
      started = m.started;
      localStorage.setItem(storageKey, m.token);
      $("link").textContent = "Connected";
      break;
    case "players":
      players = m.players;
      break;
    case "view":
      if (hashText(m.view) !== m.hash) return send({ t: "view" });
      started = true;
      version = m.v;
      view = JSON.parse(m.view);
      if (view.turn !== seat || !view.hand.includes(chosenEight)) chosenEight = null;
      break;
    case "error":
      $("problem").textContent = `Not accepted: ${m.why}.`;
      return;
  }
  $("problem").textContent = "";
  show();
}

function describe(card) {
  return `${RANK_NAMES[card[0]] ?? card[0]} of ${SUIT_NAMES[card[1]]}`;
}
function paint(element, card) {
  element.className = `card${"DH".includes(card[1]) ? " red" : ""}`;
  element.textContent = `${card[0] === "T" ? "10" : card[0]}\n${SUITS[card[1]]}`;
  element.setAttribute("aria-label", describe(card));
}
function act(action) {
  chosenEight = null;
  send({ t: "act", action });
}

function show() {
  $("waiting").hidden = started;
  $("start-row").hidden = seat !== 0 || players.length < 2;
  $("table").hidden = !view;
  $("players").replaceChildren(
    ...players.map((name, i) => {
      const item = document.createElement("li");
      const cards = view ? `: ${view.counts[i]} card${view.counts[i] === 1 ? "" : "s"}` : "";
      item.textContent = `${name}${i === seat ? " (you)" : ""}${cards}`;
      if (view?.winner < 0 && view.turn === i) item.style.color = "var(--accent)";
      return item;
    }),
  );
  if (!view) return void ($("headline").textContent = "Waiting for players");

  const over = view.winner >= 0;
  const mine = !over && view.turn === seat;
  $("headline").textContent = over
    ? view.winner === seat ? "You won" : `${players[view.winner]} won`
    : mine ? "Your turn" : `${players[view.turn]}'s turn`;
  paint($("top"), view.top);
  $("suit").textContent = `Play ${SUIT_NAMES[view.suit]} ${SUITS[view.suit]}, the same rank, or an eight.`;
  $("deck").textContent = `${view.deck} left`;
  $("draw").disabled = !mine;
  $("hand").replaceChildren(
    ...view.hand.map((card) => {
      const b = document.createElement("button");
      paint(b, card);
      b.disabled = !mine || !(card[0] === "8" || card[0] === view.top[0] || card[1] === view.suit);
      b.onclick = () => {
        if (card[0] !== "8") return act(`play ${card}`);
        chosenEight = card;
        show();
        $("suits").querySelector("button").focus();
      };
      return b;
    }),
  );
  $("suits").hidden = chosenEight === null;
}

for (const [suit, sign] of Object.entries(SUITS)) {
  const b = document.createElement("button");
  b.textContent = sign;
  b.setAttribute("aria-label", SUIT_NAMES[suit]);
  b.onclick = () => act(`play ${chosenEight} ${suit}`);
  $("suits").append(b);
}
$("draw").onclick = () => act("draw");
$("start").onclick = () => send({ t: "start" });
$("invite").value = location.href;
$("copy").onclick = async () => {
  await navigator.clipboard.writeText(location.href);
  $("copy").textContent = "Copied";
};
connect();

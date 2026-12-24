import { env, evictDurableObject, runDurableObjectAlarm, runInDurableObject, SELF } from "cloudflare:test";
import { expect, it } from "vitest";
import { hashText } from "../public/hash.js";
import { type Message, post, Socket } from "./socket";

interface View {
  seat: number;
  turn: number;
  top: string;
  suit: string;
  hand: string[];
  counts: number[];
  winner: number;
}

function read(m: Message): View {
  expect(hashText(m.view)).toBe(m.hash);
  return JSON.parse(m.view);
}
function choose(v: View): string {
  const card = v.hand.find((c) => c[0] === "8" || c[0] === v.top[0] || c[1] === v.suit);
  return card ? `play ${card}${card[0] === "8" ? " S" : ""}` : "draw";
}
async function startMatch(seats: number) {
  const { match } = await post("/matches", { seats });
  const players: Socket[] = [];
  const tokens: string[] = [];
  for (let i = 0; i < seats; ++i) {
    const s = await Socket.open(`/matches/${match}`);
    s.send({ t: "join", name: `p${i}` });
    const joined = await s.next("joined");
    expect(joined.seat).toBe(i);
    players.push(s);
    tokens.push(joined.token);
  }
  const views: Message[] = [];
  for (const p of players) views.push(await p.next("view"));
  return { match: match as string, players, tokens, views };
}
const stub = (match: string) => env.MATCH.get(env.MATCH.idFromName(match));

it("plays a whole match, sleeping between moves, and shows each player only their own hand", async () => {
  const { match, players, views } = await startMatch(3);
  let latest = views.map(read);
  for (let move = 0; latest[0]!.winner < 0; ++move) {
    expect(move).toBeLessThan(500);
    const hands = latest.map((v) => v.hand);
    expect(new Set(hands.flat()).size).toBe(hands.flat().length);
    expect(latest.map((v) => v.seat)).toEqual([0, 1, 2]);
    // Lose all memory now and then, as a sleeping object does.
    if (move % 5 === 4) {
      await runInDurableObject(stub(match), (o) => (o as any).saveNow());
      await evictDurableObject(stub(match));
    }
    const turn = latest[0]!.turn;
    // At most 10 messages a second are accepted from one player.
    await new Promise((r) => setTimeout(r, 40));
    players[turn]!.send({ t: "act", action: choose(latest[turn]!) });
    latest = [];
    for (const p of players) latest.push(read(await p.next("view")));
  }
  expect(latest[0]!.counts).toContain(Math.min(...latest[0]!.counts));
}, 30_000);

it("refuses moves out of turn and moves that break the rules", async () => {
  const { players, views } = await startMatch(2);
  const waiting = 1 - read(views[0]!).turn;
  players[waiting]!.send({ t: "act", action: "draw" });
  expect((await players[waiting]!.next("error")).why).toBe("not allowed");
  players[1 - waiting]!.send({ t: "act", action: "play XX" });
  expect((await players[1 - waiting]!.next("error")).why).toBe("not allowed");
});

it("lets a player come back to the same seat and catch up", async () => {
  const { match, players, tokens, views } = await startMatch(2);
  const turn = read(views[0]!).turn;
  const away = 1 - turn;
  players[away]!.close();
  players[turn]!.send({ t: "act", action: "draw" });
  const seen = await players[turn]!.next("view");

  const back = await Socket.open(`/matches/${match}`);
  back.send({ t: "join", token: tokens[away], have: views[0]!.v });
  expect((await back.next("joined")).seat).toBe(away);
  expect((await back.next("view")).v).toBe(seen.v);

  // Nothing is resent when nothing changed.
  const again = await Socket.open(`/matches/${match}`);
  again.send({ t: "join", token: tokens[away], have: seen.v });
  expect((await again.next("same")).v).toBe(seen.v);
  expect((await back.untilClosed()).reason).toBe("replaced");
});

it("keeps strangers out", async () => {
  const { match } = await startMatch(2);
  const s = await Socket.open(`/matches/${match}`);
  s.send({ t: "join", name: "eve", token: "0".repeat(32) });
  expect((await s.next("error")).why).toBe("the match has started");
  s.send({ t: "act", action: "draw" });
  expect((await s.untilClosed()).code).toBe(1008);
  await expect(Socket.open("/matches/0123456789abcdef")).rejects.toThrow("404");
  expect((await post("/matches", { seats: 9 })).status).toBe(400);
  expect((await SELF.fetch("https://test/nothing")).status).toBe(404);
});

it("starts early when the first player asks", async () => {
  const { match } = await post("/matches", { seats: 5 });
  const a = await Socket.open(`/matches/${match}`);
  a.send({ t: "join", name: "a" });
  a.send({ t: "start" });
  expect((await a.next("error")).why).toBe("not enough players");
  const b = await Socket.open(`/matches/${match}`);
  b.send({ t: "join", name: "b" });
  await b.next("joined");
  b.send({ t: "start" });
  expect((await b.next("error")).why).toBe("only the first player can start");
  a.send({ t: "start" });
  expect(read(await a.next("view")).counts).toEqual([5, 5]);
});

it("cuts off floods and expires idle matches", async () => {
  const { match, players } = await startMatch(2);
  for (let i = 0; i < 60; ++i) players[0]!.send({ t: "view" });
  expect((await players[0]!.untilClosed()).reason).toBe("too many messages");

  await runInDurableObject(stub(match), (o) => ((o as any).meta.lastActive = 0));
  expect(await runDurableObjectAlarm(stub(match))).toBe(true);
  expect((await players[1]!.untilClosed()).reason).toBe("match expired");
  await expect(Socket.open(`/matches/${match}`)).rejects.toThrow("404");
});

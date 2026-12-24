import { env, evictDurableObject, runDurableObjectAlarm, runInDurableObject, SELF } from "cloudflare:test";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { Socket } from "./socket";

const GB = 1e9;
const lobby = () => env.LOBBY.get(env.LOBBY.idFromName("main"));
const roomStub = (id: string) => env.ROOM.get(env.ROOM.idFromName(id));

/** Stands in for Cloudflare's relay and usage services. */
const cloud = { usage: {} as Record<string, number>, usageFails: false, issued: 0, revoked: [] as string[], checks: 0 };

beforeEach(async () => {
  Object.assign(cloud, { usage: {}, usageFails: false, issued: 0, revoked: [], checks: 0 });
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
    const url = String(input);
    if (url.endsWith("/graphql")) {
      ++cloud.checks;
      if (cloud.usageFails) return Response.json({ data: null, errors: [{ message: "down" }] });
      const groups = Object.entries(cloud.usage).map(([username, egressBytes]) => ({
        dimensions: { username }, sum: { egressBytes },
      }));
      return Response.json({ data: { viewer: { accounts: [{ callsTurnUsageAdaptiveGroups: groups }] } }, errors: null });
    }
    if (url.endsWith("/generate-ice-servers")) {
      const username = `user-${++cloud.issued}`;
      return Response.json(
        { iceServers: [{ urls: ["stun:x"] }, { urls: ["turn:x"], username, credential: "secret" }] }, { status: 201 });
    }
    const revoke = /credentials\/(.+)\/revoke$/.exec(url);
    if (revoke) {
      cloud.revoked.push(revoke[1]!);
      return new Response(null, { status: 204 });
    }
    throw new Error(`unexpected request to ${url}`);
  });
  await runInDurableObject(lobby(), (_, ctx) => {
    ctx.storage.sql.exec("DELETE FROM relay_usage");
    ctx.storage.sql.exec("DELETE FROM relay_access");
    ctx.storage.sql.exec("DELETE FROM rooms");
  });
});
afterEach(() => vi.restoreAllMocks());

async function openRoom(extra = "") {
  const host = await Socket.open(`/rooms/new?game=factory&name=${encodeURIComponent("Tony's base")}&max=5${extra}`);
  const { room, key } = await host.next("welcome");
  return { id: room as string, key: key as string, host };
}
async function list() {
  return (await (await SELF.fetch("https://test/rooms?game=factory")).json<{ rooms: any[] }>()).rooms;
}
async function askRelay(room: string) {
  const s = await Socket.open(`/rooms/${room}`);
  const { id } = await s.next("welcome");
  s.send({ t: "relay" });
  return { id: id as string, reply: await s.next("relay"), socket: s };
}

it("lists a room while its host is connected, with the current player count", async () => {
  const { id, host } = await openRoom();
  expect(await list()).toEqual([{ id, game: "factory", name: "Tony's base", players: 1, maxPlayers: 5 }]);
  host.send({ t: "status", players: 3 });
  await vi.waitFor(async () => expect((await list())[0].players).toBe(3));
  host.send({ t: "close" });
  await host.untilClosed();
  expect(await list()).toEqual([]);
  await expect(Socket.open(`/rooms/${id}`)).rejects.toThrow("404");
});

it("hides private rooms from the list but lets players join by id", async () => {
  const { id } = await openRoom("&unlisted");
  expect(await list()).toEqual([]);
  await (await Socket.open(`/rooms/${id}`)).next("welcome");
});

it("passes signals only between the host and the addressed client", async () => {
  const { id, host } = await openRoom();
  const a = await Socket.open(`/rooms/${id}`);
  const b = await Socket.open(`/rooms/${id}`);
  const idA = (await a.next("welcome")).id;
  await b.next("welcome");
  expect((await host.next("joining")).from).toBe(idA);
  await evictDurableObject(roomStub(id)); // signals survive the room sleeping
  a.send({ t: "signal", data: { sdp: "offer" } });
  expect(await host.next("signal")).toEqual({ t: "signal", from: idA, data: { sdp: "offer" } });
  host.send({ t: "signal", to: idA, data: { sdp: "answer" } });
  expect((await a.next("signal")).data).toEqual({ sdp: "answer" });
  expect(b.received).toEqual([]);
  a.close();
  expect((await host.next("gone")).from).toBe(idA);
});

it("needs the host key, and keeps the room for a host that comes straight back", async () => {
  const { id, key, host } = await openRoom();
  await expect(Socket.open(`/rooms/${id}?key=wrong`)).rejects.toThrow("403");
  host.close();
  await vi.waitFor(async () => {
    await expect(Socket.open(`/rooms/${id}`)).rejects.toThrow("409");
  });
  const back = await Socket.open(`/rooms/${id}?key=${key}`);
  await back.next("welcome");
  await (await Socket.open(`/rooms/${id}`)).next("welcome");

  back.close();
  await vi.waitFor(async () => expect(await runDurableObjectAlarm(roomStub(id))).toBe(true));
  await expect(Socket.open(`/rooms/${id}`)).rejects.toThrow("404");
  expect(await list()).toEqual([]);
});

it("closes connections that send junk or too much", async () => {
  const { id } = await openRoom();
  const junk = await Socket.open(`/rooms/${id}`);
  junk.sendRaw("not json");
  expect((await junk.untilClosed()).code).toBe(1008);
  const chatty = await Socket.open(`/rooms/${id}`);
  for (let i = 0; i < 210; ++i) chatty.send({ t: "signal", data: i });
  expect((await chatty.untilClosed()).reason).toBe("too many messages");
});

it("gives relay access when usage is low, once per connection", async () => {
  const { id } = await openRoom();
  const { reply, socket } = await askRelay(id);
  expect(reply.ok).toBe(true);
  expect(reply.ice[1].username).toBe("user-1");
  socket.send({ t: "relay" });
  await new Promise((r) => setTimeout(r, 50));
  expect(cloud.issued).toBe(1);
});

it("refuses the relay at the monthly limit", async () => {
  cloud.usage = { someone: 499.9 * GB }; // under 500, but not by enough for one more player
  const { id } = await openRoom();
  expect((await askRelay(id)).reply).toMatchObject({ ok: false, why: "monthly relay limit reached" });
  expect(cloud.issued).toBe(0);
});

it("refuses the relay when usage cannot be checked", async () => {
  cloud.usageFails = true;
  const { id } = await openRoom();
  expect((await askRelay(id)).reply).toMatchObject({ ok: false, why: "relay usage could not be checked" });
  expect(cloud.issued).toBe(0);
});

it("reserves room for players already using the relay", async () => {
  cloud.usage = { someone: 499.5 * GB }; // room for exactly two more
  const { id } = await openRoom();
  const replies = await Promise.all([askRelay(id), askRelay(id), askRelay(id), askRelay(id)]);
  expect(replies.filter((r) => r.reply.ok).length).toBe(2);
  expect(cloud.checks).toBeGreaterThan(0);
});

it("cuts off one player who uses too much, by either count", async () => {
  const { id, host } = await openRoom();
  const first = await askRelay(id);
  const second = await askRelay(id);
  const third = await askRelay(id);
  expect(third.reply.ok).toBe(true);
  host.send({ t: "relayUsed", client: first.id, bytes: 1000 });
  host.send({ t: "relayUsed", client: first.id, bytes: 0.3 * GB });
  await vi.waitFor(() => expect(cloud.revoked).toEqual(["user-1"]));

  cloud.usage = { "user-2": 0.3 * GB, "user-3": 0.01 * GB };
  expect(second.reply.ok).toBe(true);
  expect(await runDurableObjectAlarm(lobby())).toBe(true);
  expect(cloud.revoked).toEqual(["user-1", "user-2"]);
});

it("cuts everyone off when the month's limit is passed", async () => {
  const { id } = await openRoom();
  await askRelay(id);
  await askRelay(id);
  cloud.usage = { stranger: 501 * GB };
  await runDurableObjectAlarm(lobby());
  expect(cloud.revoked.sort()).toEqual(["user-1", "user-2"]);
});

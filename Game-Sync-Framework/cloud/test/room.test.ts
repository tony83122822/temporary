import { createScheduledController, env, evictDurableObject, runDurableObjectAlarm, runInDurableObject, SELF } from "cloudflare:test";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import worker from "../src/index";
import { post, Socket } from "./socket";

const GB = 1e9;
const lobby = () => env.LOBBY.get(env.LOBBY.idFromName("main"));
const roomStub = (id: string) => env.ROOM.get(env.ROOM.idFromName(id));

const CODE = "test-host-code-0123"; // as in vitest.config.ts

/** Stands in for Cloudflare's relay and usage services. */
const fresh = () => ({
  usage: {} as Record<string, number>, today: 0, usageFails: false, tokenFails: false, deleteFails: false,
  issued: 0, revoked: [] as string[], checks: 0, deleted: 0,
  // Keys of the account that this service was not set up with.
  otherKeys: [] as string[], otherDeleted: [] as string[],
  sfuApps: [] as string[], sfuDeleted: [] as string[],
});
let cloud = fresh();

beforeEach(async () => {
  cloud = fresh();
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const url = String(input);
    if (url.endsWith("/graphql")) {
      ++cloud.checks;
      if (cloud.usageFails) return Response.json({ data: null, errors: [{ message: "down" }] });
      const users = Object.entries(cloud.usage).map(([username, egressBytes]) => ({
        dimensions: { username }, sum: { egressBytes },
      }));
      const month = [{ sum: { egressBytes: users.reduce((n, u) => n + u.sum.egressBytes, 0) } }];
      const today = [{ sum: { egressBytes: cloud.today } }];
      return Response.json({ data: { viewer: { accounts: [{ month, today, users }] } }, errors: null });
    }
    if (url.endsWith("/accounts/test-account/realtime/turn_keys/test-key")) {
      if (init?.method === "PUT") return new Response("{}", { status: cloud.tokenFails ? 403 : 200 });
      if (init?.method === "DELETE") {
        if (cloud.deleteFails) return new Response("{}", { status: 500 });
        ++cloud.deleted;
        return Response.json({});
      }
    }
    if (url.endsWith("/accounts/test-account/realtime/turn_keys")) {
      return Response.json({ result: ["test-key", ...cloud.otherKeys].map((uid) => ({ uid })) });
    }
    const other = /\/realtime\/turn_keys\/([^/]+)$/.exec(url);
    if (other && init?.method === "DELETE") {
      if (cloud.deleteFails) return new Response("{}", { status: 500 });
      cloud.otherDeleted.push(other[1]!);
      cloud.otherKeys = cloud.otherKeys.filter((k) => k !== other[1]);
      return Response.json({});
    }
    if (url.endsWith("/accounts/test-account/realtime/sfu_apps")) {
      return Response.json({ result: cloud.sfuApps.map((uid) => ({ uid })) });
    }
    const sfu = /\/realtime\/sfu_apps\/([^/]+)$/.exec(url);
    if (sfu && init?.method === "DELETE") {
      cloud.sfuDeleted.push(sfu[1]!);
      cloud.sfuApps = cloud.sfuApps.filter((a) => a !== sfu[1]);
      return Response.json({});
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
  await sql("DELETE FROM relay_usage", "DELETE FROM relay_access", "DELETE FROM relay_key", "DELETE FROM relay_blind", "DELETE FROM rooms");
});
afterEach(() => vi.restoreAllMocks());

async function sql(...statements: string[]) {
  await runInDurableObject(lobby(), (_, ctx) => {
    for (const s of statements) ctx.storage.sql.exec(s);
  });
}
const status = async () => (await SELF.fetch("https://test/relay")).json<Record<string, any>>();

async function openRoom(extra = "") {
  const host = await Socket.open(`/rooms/new?game=factory&name=${encodeURIComponent("Tony's base")}&max=5${extra}`);
  const { room, key } = await host.next("welcome");
  return { id: room as string, key: key as string, host };
}
async function openRelayRoom() {
  const room = await openRoom();
  room.host.send({ t: "allowRelay", code: CODE });
  expect(await room.host.next("relayAllowed")).toMatchObject({ ok: true });
  return room;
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
  const { id } = await openRelayRoom();
  const { reply, socket } = await askRelay(id);
  expect(reply.ok).toBe(true);
  expect(reply.ice[1].username).toBe("user-1");
  socket.send({ t: "relay" });
  await new Promise((r) => setTimeout(r, 50));
  expect(cloud.issued).toBe(1);
  expect(await status()).toMatchObject({ state: "on", active: 1, monthLimitGB: 100, dayLimitGB: 5 });
});

it("gives no relay access in a room whose host lacks the relay code", async () => {
  const { id, host } = await openRoom();
  host.send({ t: "allowRelay", code: "a-wrong-code-0123456" });
  expect(await host.next("relayAllowed")).toMatchObject({ ok: false });
  expect((await askRelay(id)).reply).toMatchObject({ ok: false, why: "the host has not turned on the relay" });
  expect(cloud.issued).toBe(0);
});

it("refuses the relay when its key could not be deleted in an emergency", async () => {
  cloud.tokenFails = true;
  const { id } = await openRelayRoom();
  expect((await askRelay(id)).reply).toMatchObject({ ok: false, why: "relay is off: its emergency stop does not work" });
  expect(cloud.issued).toBe(0);
});

it("refuses the relay close to the monthly or daily limit, and keeps the key", async () => {
  const { id } = await openRelayRoom();
  cloud.usage = { mine: 99.9 * GB };
  await sql("INSERT INTO relay_access (username, room, client, day, expires) VALUES ('mine', 'old', 'old', '2000-01-01', 0)");
  expect((await askRelay(id)).reply).toMatchObject({ ok: false, why: "monthly relay limit reached" });
  cloud.usage = {};
  cloud.today = 4.9 * GB;
  await sql("DELETE FROM relay_usage");
  expect((await askRelay(id)).reply).toMatchObject({ ok: false, why: "daily relay limit reached" });
  expect(cloud).toMatchObject({ issued: 0, deleted: 0 });
});

it("refuses the relay when usage cannot be checked", async () => {
  cloud.usageFails = true;
  const { id } = await openRelayRoom();
  expect((await askRelay(id)).reply).toMatchObject({ ok: false, why: "relay usage could not be checked" });
  expect(cloud).toMatchObject({ issued: 0, deleted: 0 });
});

it("reserves room for players already using the relay", async () => {
  cloud.today = 4.5 * GB; // room for exactly two more
  const { id } = await openRelayRoom();
  const replies = await Promise.all([askRelay(id), askRelay(id), askRelay(id), askRelay(id)]);
  expect(replies.filter((r) => r.reply.ok).length).toBe(2);
});

it("limits relayed players per room and in total", async () => {
  const rooms = [await openRelayRoom(), await openRelayRoom()];
  const whys: (string | undefined)[] = [];
  for (const { id } of rooms) for (let i = 0; i < 9; ++i) whys.push((await askRelay(id)).reply.why);
  expect(cloud.issued).toBe(10);
  expect(whys[8]).toBe("too many relayed players in this room");
  expect(whys[11]).toBe("too many relayed players");
});

it("cuts off one player who uses too much, by either count", async () => {
  const { id, host } = await openRelayRoom();
  const first = await askRelay(id);
  await askRelay(id);
  expect((await askRelay(id)).reply.ok).toBe(true);
  host.send({ t: "relayUsed", client: first.id, bytes: 1000 });
  host.send({ t: "relayUsed", client: first.id, bytes: 0.3 * GB });
  await vi.waitFor(() => expect(cloud.revoked).toEqual(["user-1"]));

  cloud.usage = { "user-2": 0.3 * GB, "user-3": 0.01 * GB };
  await lobby().checkRelay();
  expect(cloud.revoked).toEqual(["user-1", "user-2"]);
  expect(cloud.deleted).toBe(0);
});

it.each([
  ["monthly limit reached", () => (cloud.usage = { "user-1": 100 * GB })],
  ["daily limit reached", () => (cloud.today = 5 * GB)],
  ["traffic from access this service did not give out", () => (cloud.usage = { stranger: 1.1 * GB })],
])("cuts everyone off and deletes the key: %s", async (why, happen) => {
  const { id } = await openRelayRoom();
  await askRelay(id);
  await askRelay(id);
  cloud.otherKeys = ["other-key"];
  cloud.sfuApps = ["sfu-app"];
  happen();
  await lobby().checkRelay();
  expect(cloud.sfuDeleted).toEqual(["sfu-app"]);
  // The allowance is the account's, so another key would keep spending it.
  expect(cloud.otherDeleted).toEqual(["other-key"]);
  expect(cloud.revoked.sort()).toEqual(["user-1", "user-2"]);
  expect(cloud.deleted).toBe(1);
  expect(await status()).toMatchObject({ state: "stopped", why, keyDeleted: true, active: 0 });

  // It stays stopped, even when the figures are low again.
  Object.assign(cloud, { usage: {}, today: 0 });
  await sql("DELETE FROM relay_usage");
  expect((await askRelay(id)).reply).toMatchObject({ ok: false, why: "relay is stopped" });
  expect(cloud.issued).toBe(2);
});

it("keeps trying until the key is deleted", async () => {
  cloud.today = 6 * GB;
  cloud.deleteFails = true;
  await lobby().checkRelay();
  expect(await status()).toMatchObject({ state: "stopped", keyDeleted: false });
  cloud.deleteFails = false;
  await lobby().checkRelay();
  expect(await status()).toMatchObject({ state: "stopped", keyDeleted: true });
  await lobby().checkRelay();
  expect(cloud.deleted).toBe(1);
});

it("deletes a key made after the stop, while the limit is still passed", async () => {
  cloud.today = 6 * GB;
  await lobby().checkRelay();
  cloud.otherKeys = ["new-key"];
  cloud.deleteFails = true;
  await lobby().checkRelay();
  expect(cloud.otherDeleted).toEqual([]);
  cloud.deleteFails = false;
  await lobby().checkRelay();
  expect(cloud.otherDeleted).toEqual(["new-key"]);
});

it("cuts everyone off and deletes the keys when usage stays unreadable", async () => {
  const { id } = await openRelayRoom();
  await askRelay(id);
  cloud.otherKeys = ["other-key"];
  cloud.usageFails = true;
  await lobby().checkRelay();
  expect(cloud).toMatchObject({ revoked: [], deleted: 0, otherDeleted: [] });
  await sql("UPDATE relay_usage SET checked_at = checked_at - 16 * 60 * 1000", "UPDATE relay_blind SET since = since - 16 * 60 * 1000");
  await lobby().checkRelay();
  expect(cloud).toMatchObject({ revoked: ["user-1"], deleted: 1, otherDeleted: ["other-key"] });
  expect(await status()).toMatchObject({ state: "stopped", why: "usage could not be read", keyDeleted: true });
});

it("forgets an old outage once usage can be read again", async () => {
  cloud.usageFails = true;
  await lobby().checkRelay();
  await sql("UPDATE relay_blind SET since = since - 16 * 60 * 1000");
  cloud.usageFails = false;
  await lobby().checkRelay();
  cloud.usageFails = true;
  await lobby().checkRelay();
  expect(cloud.deleted).toBe(0);
});

it("stops by hand, with the relay code only, and deletes every key", async () => {
  const { id } = await openRelayRoom();
  await askRelay(id);
  cloud.otherKeys = ["other-key"];
  cloud.sfuApps = ["sfu-app"];
  expect(await post("/relay/stop", { code: "wrong" })).toMatchObject({ status: 403 });
  expect(cloud).toMatchObject({ deleted: 0, otherDeleted: [], sfuDeleted: [] });
  expect(await post("/relay/stop", { code: CODE })).toMatchObject({ status: 200, state: "stopped", keyDeleted: true });
  expect(cloud).toMatchObject({ revoked: ["user-1"], otherDeleted: ["other-key"], sfuDeleted: ["sfu-app"] });
});

it("reads the usage on a schedule", async () => {
  await worker.scheduled(createScheduledController(), env);
  expect(cloud.checks).toBe(1);
  expect((await status()).checkedAt).toBeGreaterThan(0);
});

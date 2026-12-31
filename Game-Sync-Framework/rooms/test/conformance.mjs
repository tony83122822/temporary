// The access rules of a room, checked the same way against both backends:
//   node conformance.mjs firebase     (inside the Firebase emulators)
//   node conformance.mjs cloudflare   (with the Worker running locally)
// The Godot client relies on these: a player must never read another seat's
// view, take a taken seat, or speak for somebody else.
import assert from "node:assert/strict";

const backend = process.argv[2];
const FIREBASE_AUTH = process.env.GSF_FIREBASE_AUTH ?? "http://127.0.0.1:9099/identitytoolkit.googleapis.com/v1";
const FIREBASE_DB = process.env.GSF_FIREBASE_DB ?? "http://127.0.0.1:9000";
const FIREBASE_NS = process.env.GSF_FIREBASE_NS ?? "demo-gsf-default-rtdb";
const CLOUDFLARE = process.env.GSF_CLOUDFLARE ?? "ws://127.0.0.1:8787";

const sleep = (ms) => new Promise((done) => setTimeout(done, ms));
async function until(check, what) {
  for (let i = 0; i < 100; ++i) {
    if (check()) return;
    await sleep(50);
  }
  assert.fail(`timed out waiting for ${what}`);
}

// Firebase streams changes: "put" replaces what is at a path below the watched
// one, "patch" replaces the named children of it. null removes.
function merge(value, event, { path, data }) {
  const root = { "": value };
  const set = (keys, v) => {
    let node = root;
    for (const key of keys.slice(0, -1)) node = node[key] ??= {};
    if (v === null) delete node[keys.at(-1)];
    else node[keys.at(-1)] = v;
  };
  const base = ["", ...path.split("/").filter(Boolean)];
  if (event === "put") set(base, data);
  else for (const [key, v] of Object.entries(data)) set([...base, ...key.split("/")], v);
  return root[""] ?? null;
}

// Every client below answers the same calls:
//   get(path) -> {ok, value}   update({path: value}) -> bool
//   remove() -> bool           watch(path) -> {values, denied, stop()}
async function firebaseUser() {
  const reply = await fetch(`${FIREBASE_AUTH}/accounts:signUp?key=local`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ returnSecureToken: true }),
  });
  const { idToken, localId } = await reply.json();
  return (room) => {
    const url = (path, token = idToken) =>
      `${FIREBASE_DB}/rooms/${room}${path ? "/" + path : ""}.json?ns=${FIREBASE_NS}${token ? "&auth=" + token : ""}`;
    const streams = [];
    return {
      uid: localId,
      async get(path) {
        const r = await fetch(url(path));
        return { ok: r.ok, value: r.ok ? await r.json() : null };
      },
      async update(values) {
        return (await fetch(url(""), { method: "PATCH", body: JSON.stringify(values) })).ok;
      },
      async remove() {
        return (await fetch(url(""), { method: "DELETE" })).ok;
      },
      async watch(path) {
        const abort = new AbortController();
        streams.push(abort);
        const seen = { values: [], denied: false, stop: () => abort.abort() };
        const r = await fetch(url(path), { headers: { Accept: "text/event-stream" }, signal: abort.signal });
        if (!r.ok) {
          seen.denied = true;
          return seen;
        }
        (async () => {
          let text = "";
          let value = null;
          for await (const chunk of r.body) {
            text += new TextDecoder().decode(chunk);
            for (let end; (end = text.indexOf("\n\n")) >= 0; text = text.slice(end + 2)) {
              const [, event, data] = /^event: (\S+)\ndata: (.*)$/s.exec(text.slice(0, end)) ?? [];
              if (event !== "put" && event !== "patch") continue;
              value = merge(value, event, JSON.parse(data));
              seen.values.push(structuredClone(value));
            }
          }
        })().catch(() => {});
        return seen;
      },
      close() {
        for (const s of streams) s.abort();
      },
    };
  };
}

async function cloudflareUser() {
  const token = [...crypto.getRandomValues(new Uint8Array(16))].map((b) => b.toString(16).padStart(2, "0")).join("");
  return async (room, signIn = true) => {
    const ws = new WebSocket(`${CLOUDFLARE}/rooms/${room}`);
    const waiting = new Map();
    const watches = new Map();
    let next = 0;
    ws.onmessage = (event) => {
      const m = JSON.parse(event.data);
      if (m.watch !== undefined) watches.get(m.watch)?.values.push(m.value);
      else waiting.get(m.id)?.(m);
    };
    await new Promise((done, failed) => ((ws.onopen = done), (ws.onerror = failed)));
    ws.onclose = () => waiting.forEach((done) => done({ ok: false }));
    const ask = (message) =>
      new Promise((done) => {
        if (ws.readyState !== WebSocket.OPEN) return done({ ok: false });
        waiting.set(++next, done);
        ws.send(JSON.stringify({ id: next, ...message }));
      });
    const hello = signIn ? await ask({ op: "auth", token }) : {};
    return {
      uid: hello.value,
      async get(path) {
        const m = await ask({ op: "get", path });
        return { ok: m.ok, value: m.value ?? null };
      },
      async update(values) {
        return (await ask({ op: "update", values })).ok;
      },
      async remove() {
        return (await ask({ op: "remove" })).ok;
      },
      async watch(path) {
        const seen = { values: [], denied: false, stop: () => watches.delete(path) };
        watches.set(path, seen);
        seen.denied = !(await ask({ op: "watch", path })).ok;
        return seen;
      },
      close: () => ws.close(),
    };
  };
}

const newUser = backend === "firebase" ? firebaseUser : backend === "cloudflare" ? cloudflareUser : null;
assert(newUser, "name a backend: firebase or cloudflare");

const code = () => Array.from({ length: 6 }, () => "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"[(Math.random() * 32) | 0]).join("");

/** A room with a host, two seated players and one outsider. */
async function table() {
  const room = code();
  const users = await Promise.all([newUser(), newUser(), newUser(), newUser()]);
  const [host, ann, bob, eve] = await Promise.all(users.map((open) => open(room)));
  assert(await host.update({ meta: { host: host.uid, game: "crazy_eights", seats: 3 } }), "host makes the room");
  assert(await host.update({ "inbox/s0": seat(host, "host") }), "host takes seat 0");
  assert(await ann.update({ "inbox/s1": seat(ann, "ann") }), "ann takes seat 1");
  assert(await bob.update({ "inbox/s2": seat(bob, "bob") }), "bob takes seat 2");
  return { room, host, ann, bob, eve, users, close: () => [host, ann, bob, eve].forEach((c) => c.close()) };
}
const seat = (user, name, id = 0, action = "") => ({ uid: user.uid, name, id, action });
const view = (v, text) => ({ v, json: text });

const tests = {
  async "only the creator controls a room's settings"(t) {
    assert.equal((await t.ann.get("meta")).value.game, "crazy_eights", "players can read what they join");
    assert(!(await t.eve.update({ meta: { host: t.eve.uid, game: "goofspiel", seats: 2 } })), "no taking over");
    assert(!(await t.host.update({ meta: { host: t.host.uid, game: "goofspiel", seats: 2 } })), "fixed once made");
    assert.equal((await t.host.get("meta")).value.game, "crazy_eights");
  },

  async "a taken seat cannot be taken or spoken for"(t) {
    assert(!(await t.eve.update({ "inbox/s1": seat(t.eve, "eve") })), "seat is taken");
    assert(!(await t.eve.update({ "inbox/s1": seat(t.ann, "ann", 5, "draw") })), "cannot act as ann");
    assert(!(await t.bob.update({ "inbox/s1": seat(t.ann, "ann", 5, "draw") })), "nor can another player");
    assert(!(await t.host.update({ "inbox/s1": seat(t.host, "host") })), "nor the host");
    assert(await t.ann.update({ "inbox/s1": seat(t.ann, "ann", 1, "draw") }), "the owner can act");
    assert.equal((await t.host.get("inbox")).value.s1.action, "draw", "and the referee sees it");
  },

  async "hidden cards reach only their owner"(t) {
    assert(await t.host.update({ "views/s1": view(1, "ann's hand"), "views/s2": view(1, "bob's hand") }));
    assert.equal((await t.ann.get("views/s1")).value.json, "ann's hand");
    assert(!(await t.ann.get("views/s2")).ok, "not another player's view");
    assert(!(await t.ann.get("views")).ok, "not all views at once");
    assert(!(await t.ann.get("")).ok, "not the whole room");
    assert(!(await t.ann.get("inbox")).ok, "not what the others play");
    assert(!(await t.eve.get("views/s1")).ok, "nothing for outsiders");
    assert(!(await t.ann.update({ "views/s1": view(2, "four aces") })), "only the referee writes views");
  },

  async "an update with one forbidden part changes nothing"(t) {
    assert(await t.host.update({ "views/s1": view(1, "first") }));
    assert(!(await t.host.update({ "views/s1": view(2, "second"), "inbox/s2": seat(t.host, "x") })));
    assert.equal((await t.ann.get("views/s1")).value.json, "first");
  },

  async "a watcher is told of changes"(t) {
    const mine = await t.ann.watch("views/s1");
    const inbox = await t.host.watch("inbox");
    assert((await t.eve.watch("views/s1")).denied, "outsiders cannot watch");
    assert((await t.bob.watch("views/s1")).denied, "players cannot watch each other");
    await t.host.update({ "views/s1": view(1, "dealt") });
    await until(() => mine.values.at(-1)?.json === "dealt", "ann's view");
    await t.ann.update({ "inbox/s1": seat(t.ann, "ann", 1, "draw") });
    await until(() => inbox.values.at(-1)?.s1?.action === "draw", "the host's inbox");
    assert.equal(inbox.values.at(-1).s2.name, "bob", "with the other seats still there");
  },

  async "malformed data is refused"(t) {
    for (const [what, who, values] of [
      ["a seat beyond the last", t.eve, { "inbox/s9": seat(t.eve, "eve") }],
      ["a long name", t.eve, { "inbox/s3": seat(t.eve, "n".repeat(33)) }],
      ["a long action", t.ann, { "inbox/s1": seat(t.ann, "ann", 1, "a".repeat(65)) }],
      ["an extra field", t.ann, { "inbox/s1": { ...seat(t.ann, "ann"), more: "x".repeat(4000) } }],
      ["a missing field", t.ann, { "inbox/s1": { uid: t.ann.uid } }],
      ["a huge view", t.host, { "views/s1": view(1, "x".repeat(5000)) }],
      ["an unknown part", t.host, { notes: "x" }],
    ]) {
      assert(!(await who.update(values)), what);
    }
    const [open] = [await newUser()];
    const lone = await open(code());
    assert(!(await lone.update({ "inbox/s1": seat(lone, "lone") })), "no seat in a room that does not exist");
    assert(!(await lone.update({ meta: { host: lone.uid, game: "crazy_eights", seats: 9 } })), "too many seats");
    lone.close();
  },

  async "only the host can remove the room"(t) {
    assert(!(await t.ann.remove()), "not a player");
    assert(await t.host.remove());
    assert.equal((await t.host.get("meta")).value, null);
  },

  async "nothing without signing in"(t) {
    if (backend === "firebase") {
      const r = await fetch(`${FIREBASE_DB}/rooms/${t.room}/meta.json?ns=${FIREBASE_NS}`);
      assert(!r.ok);
    } else {
      const stranger = await (await newUser())(t.room, false);
      assert(!(await stranger.get("meta")).ok);
      stranger.close();
    }
  },
};

let failed = 0;
for (const [name, test] of Object.entries(tests)) {
  const t = await table();
  try {
    await test(t);
    console.log(`ok    ${name}`);
  } catch (error) {
    ++failed;
    console.log(`FAIL  ${name}: ${error.message}`);
  }
  t.close();
}
console.log(`${backend}: ${Object.keys(tests).length - failed} of ${Object.keys(tests).length} passed`);
process.exit(failed ? 1 : 0);

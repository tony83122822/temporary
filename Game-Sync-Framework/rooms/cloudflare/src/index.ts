// Rooms for turn-based games: one Durable Object is one shared database that
// holds one room. It runs no game rules. It only applies the same access rules
// as firebase/database.rules.json, so the two backends behave alike.
//
//   WS /rooms/CODE
//   client:  {id, op:"auth", token}       token is a secret the player keeps
//            {id, op:"get", path}
//            {id, op:"update", values}    {path: value}, all applied or none
//            {id, op:"watch", path}       current value, then every change
//            {id, op:"remove"}            the host closes the room
//   server:  {id, ok, value?}             value of "auth" is the player's id
//            {watch: path, value}
//
// Paths: meta, inbox, inbox/s0..s4, views/s0..s4.
import { DurableObject } from "cloudflare:workers";

interface Env {
  ROOMS: DurableObjectNamespace<Room>;
}
interface Link {
  uid: string | null;
  watching: string[];
}
type Json = Record<string, unknown>;

const SEAT = /^s[0-4]$/;
const IDLE_LIMIT_MS = 24 * 60 * 60 * 1000;
const MAX_MESSAGE = 32 * 1024;
const MAX_LINKS = 12;
const MESSAGES_PER_SECOND = 20;
const MESSAGE_BURST = 60;

const isObject = (v: unknown): v is Json => typeof v === "object" && v !== null && !Array.isArray(v);
const isText = (v: unknown, max: number): v is string => typeof v === "string" && v.length <= max;
const isCount = (v: unknown): v is number => typeof v === "number" && Number.isInteger(v) && v >= 0;
const hasExactly = (v: Json, ...keys: string[]) =>
  Object.keys(v).length === keys.length && keys.every((k) => k in v);

export class Room extends DurableObject<Env> {
  private readonly allowance = new Map<WebSocket, { left: number; at: number }>();

  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair("ping", "pong"));
    // WITHOUT ROWID: one row written per entry instead of two (table and index).
    ctx.storage.sql.exec("CREATE TABLE IF NOT EXISTS entries (path TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID");
  }

  override async fetch(): Promise<Response> {
    if (this.ctx.getWebSockets().length >= MAX_LINKS) return new Response("Too many connections", { status: 429 });
    const { 0: client, 1: server } = new WebSocketPair();
    this.ctx.acceptWebSocket(server);
    server.serializeAttachment({ uid: null, watching: [] } satisfies Link);
    return new Response(null, { status: 101, webSocket: client });
  }

  override async webSocketMessage(ws: WebSocket, raw: string | ArrayBuffer): Promise<void> {
    if (!this.withinRate(ws)) return ws.close(1008, "too many messages");
    if (typeof raw !== "string" || raw.length > MAX_MESSAGE) return ws.close(1008, "bad message");
    let m: unknown;
    try {
      m = JSON.parse(raw);
    } catch {
      return ws.close(1008, "bad message");
    }
    if (!isObject(m) || !isCount(m.id)) return ws.close(1008, "bad message");
    const link = ws.deserializeAttachment() as Link;
    const reply = (ok: boolean, value?: unknown) => send(ws, { id: m.id, ok, value });

    if (m.op === "auth") {
      if (link.uid !== null || !isText(m.token, 64) || m.token.length < 32) return reply(false);
      const hash = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(m.token));
      link.uid = [...new Uint8Array(hash).slice(0, 16)].map((b) => b.toString(16).padStart(2, "0")).join("");
      ws.serializeAttachment(link);
      return reply(true, link.uid);
    }
    const uid = link.uid;
    if (uid === null) return reply(false);

    switch (m.op) {
      case "get": {
        if (!isText(m.path, 16) || !this.mayRead(uid, m.path)) return reply(false);
        return reply(true, this.read(m.path));
      }
      case "watch": {
        if (!isText(m.path, 16) || !this.mayRead(uid, m.path)) return reply(false);
        if (!link.watching.includes(m.path)) {
          if (link.watching.length >= 4) return reply(false);
          link.watching.push(m.path);
          ws.serializeAttachment(link);
        }
        send(ws, { watch: m.path, value: this.read(m.path) });
        return reply(true);
      }
      case "update":
        return reply(isObject(m.values) && (await this.update(uid, m.values)));
      case "remove": {
        if (this.host() !== uid) return reply(false);
        await this.clear();
        return reply(true);
      }
      default:
        return reply(false);
    }
  }

  override async webSocketClose(ws: WebSocket): Promise<void> {
    this.allowance.delete(ws);
  }

  override async alarm(): Promise<void> {
    await this.clear();
    for (const ws of this.ctx.getWebSockets()) ws.close(1000, "the room expired");
  }

  /** Empties the room and tells the watchers, who stay connected. */
  private async clear(): Promise<void> {
    this.ctx.storage.sql.exec("DELETE FROM entries");
    await this.ctx.storage.deleteAlarm();
    for (const ws of this.ctx.getWebSockets()) {
      for (const path of (ws.deserializeAttachment() as Link).watching) send(ws, { watch: path, value: null });
    }
  }

  private get<T>(path: string): T | null {
    const row = this.ctx.storage.sql.exec<{ value: string }>("SELECT value FROM entries WHERE path = ?", path).toArray()[0];
    return row ? (JSON.parse(row.value) as T) : null;
  }

  private host(): string | null {
    return this.get<{ host: string }>("meta")?.host ?? null;
  }

  private read(path: string): unknown {
    if (path !== "inbox") return this.get(path);
    const rows = this.ctx.storage.sql
      .exec<{ path: string; value: string }>("SELECT path, value FROM entries WHERE path LIKE 'inbox/%'")
      .toArray();
    return rows.length ? Object.fromEntries(rows.map((r) => [r.path.slice(6), JSON.parse(r.value)])) : null;
  }

  private mayRead(uid: string, path: string): boolean {
    if (path === "meta") return true;
    const host = this.host() === uid;
    if (path === "inbox") return host;
    const [part, seat, extra] = path.split("/");
    if (extra !== undefined || !seat || !SEAT.test(seat) || (part !== "inbox" && part !== "views")) return false;
    return (part === "views" && host) || this.get<{ uid: string }>(`inbox/${seat}`)?.uid === uid;
  }

  /** Judged against the room as it was, then applied together. */
  private mayWrite(uid: string, path: string, value: unknown): boolean {
    if (!isObject(value)) return false;
    const host = this.host();
    if (path === "meta") {
      return (
        host === null &&
        hasExactly(value, "host", "game", "seats") &&
        value.host === uid &&
        isText(value.game, 32) &&
        isCount(value.seats) &&
        value.seats >= 2 &&
        value.seats <= 5
      );
    }
    const [part, seat, extra] = path.split("/");
    if (extra !== undefined || !seat || !SEAT.test(seat) || host === null) return false;
    if (part === "views") {
      return host === uid && hasExactly(value, "v", "json") && isCount(value.v) && isText(value.json, 4096);
    }
    if (part !== "inbox") return false;
    const taken = this.get<{ uid: string }>(path);
    return (
      (taken === null || taken.uid === uid) &&
      hasExactly(value, "uid", "name", "id", "action") &&
      value.uid === uid &&
      isText(value.name, 32) &&
      isCount(value.id) &&
      isText(value.action, 64)
    );
  }

  private async update(uid: string, values: Json): Promise<boolean> {
    const entries = Object.entries(values);
    if (entries.length < 1 || entries.length > 12) return false;
    if (!entries.every(([path, value]) => this.mayWrite(uid, path, value))) return false;
    this.ctx.storage.transactionSync(() => {
      for (const [path, value] of entries) {
        this.ctx.storage.sql.exec("INSERT OR REPLACE INTO entries (path, value) VALUES (?, ?)", path, JSON.stringify(value));
      }
    });
    await this.ctx.storage.setAlarm(Date.now() + IDLE_LIMIT_MS);

    const changed = new Set(entries.map(([path]) => path));
    if (entries.some(([path]) => path.startsWith("inbox/"))) changed.add("inbox");
    for (const ws of this.ctx.getWebSockets()) {
      for (const path of (ws.deserializeAttachment() as Link).watching) {
        if (changed.has(path)) send(ws, { watch: path, value: this.read(path) });
      }
    }
    return true;
  }

  private withinRate(ws: WebSocket): boolean {
    const now = Date.now();
    const a = this.allowance.get(ws) ?? { left: MESSAGE_BURST, at: now };
    a.left = Math.min(MESSAGE_BURST, a.left + ((now - a.at) / 1000) * MESSAGES_PER_SECOND) - 1;
    a.at = now;
    this.allowance.set(ws, a);
    return a.left >= 0;
  }
}

function send(ws: WebSocket, message: object): void {
  try {
    ws.send(JSON.stringify(message));
  } catch {
    // The link is closing. A watch sends the current value on reconnect.
  }
}

export default {
  async fetch(request, env): Promise<Response> {
    const [, kind, code, extra] = new URL(request.url).pathname.split("/");
    if (kind !== "rooms" || extra !== undefined || !/^[A-Z2-9]{6}$/.test(code ?? "")) {
      return new Response("Not found", { status: 404 });
    }
    if (request.headers.get("Upgrade") !== "websocket") return new Response("A WebSocket is needed", { status: 426 });
    return env.ROOMS.get(env.ROOMS.idFromName(code!)).fetch(request);
  },
} satisfies ExportedHandler<Env>;

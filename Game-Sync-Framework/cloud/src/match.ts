// Cloud-hosted mode: one Durable Object runs one match.
//
// Client to server (JSON):
//   {t:"join", name, token?, have?}  have = version of the view already held
//   {t:"start"}                      seat 0 starts before every seat is taken
//   {t:"act", action}
//   {t:"view"}                       the held view failed its hash; resend it
// Server to client:
//   {t:"joined", seat, token, players, started}
//   {t:"players", players}
//   {t:"view", v, hash, view}        view is text; hash covers exactly that text
//   {t:"same", v}                    nothing changed while away
//   {t:"error", why}
import { DurableObject } from "cloudflare:workers";
import { type Env, parseMessage, randomId, text } from "./env";
import { hashText } from "../public/hash.js";
import { Game } from "./game";

interface Seat {
  name: string;
  token: string;
}
interface Meta {
  seats: number;
  started: boolean;
  version: number;
  players: Seat[];
  /** Milliseconds since the epoch. */
  lastActive: number;
}

const SAVE_INTERVAL_MS = 1000;
const IDLE_LIMIT_MS = 24 * 60 * 60 * 1000;
const MAX_MESSAGE = 512;
const MESSAGES_PER_SECOND = 10;
const MESSAGE_BURST = 30;

export class Match extends DurableObject<Env> {
  private meta: Meta | null = null;
  private game: Game | null = null;
  private lastSave = 0;
  private saveTimer: ReturnType<typeof setTimeout> | null = null;
  private readonly allowance = new Map<WebSocket, { left: number; at: number }>();

  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair("ping", "pong"));
    ctx.storage.sql.exec("CREATE TABLE IF NOT EXISTS match (id INTEGER PRIMARY KEY, meta TEXT NOT NULL, state BLOB)");
    // The object sleeps between moves, so this also runs after each wake-up.
    const row = ctx.storage.sql.exec<{ meta: string; state: ArrayBuffer | null }>("SELECT meta, state FROM match").toArray()[0];
    if (!row) return;
    this.meta = JSON.parse(row.meta) as Meta;
    if (row.state) {
      this.game = new Game();
      if (!this.game.load(new Uint8Array(row.state))) throw new Error("saved match is unreadable");
    }
  }

  /** Returns false if the number of seats does not suit the game. */
  async create(seats: number): Promise<boolean> {
    if (this.meta) return false;
    const game = new Game();
    if (!Number.isInteger(seats) || seats < game.minPlayers || seats > game.maxPlayers) return false;
    this.meta = { seats, started: false, version: 0, players: [], lastActive: Date.now() };
    this.saveNow();
    await this.ctx.storage.setAlarm(Date.now() + IDLE_LIMIT_MS);
    return true;
  }

  override async fetch(): Promise<Response> {
    if (!this.meta) return new Response("No such match", { status: 404 });
    if (this.ctx.getWebSockets().length >= this.meta.seats * 2) return new Response("Too many connections", { status: 429 });
    const { 0: client, 1: server } = new WebSocketPair();
    this.ctx.acceptWebSocket(server);
    return new Response(null, { status: 101, webSocket: client });
  }

  override async webSocketMessage(ws: WebSocket, raw: string | ArrayBuffer): Promise<void> {
    if (!this.withinRate(ws)) return ws.close(1008, "too many messages");
    const m = parseMessage(raw, MAX_MESSAGE);
    if (!m || !this.meta) return ws.close(1008, "bad message");
    const seat = ws.deserializeAttachment() as number | null;

    if (m.t === "join") return this.join(ws, m);
    if (seat === null) return ws.close(1008, "join first");
    if (m.t === "start") return seat === 0 ? this.start(ws) : fail(ws, "only the first player can start");
    if (m.t === "view") return this.sendView(ws, seat);
    if (m.t !== "act") return fail(ws, "unknown message");

    const action = text(m.action, 64);
    if (!this.game || !action || !this.game.act(seat, action)) return fail(ws, "not allowed");
    this.changed();
  }

  override async webSocketClose(ws: WebSocket): Promise<void> {
    this.allowance.delete(ws);
  }

  override async alarm(): Promise<void> {
    if (!this.meta) return;
    const idleUntil = this.meta.lastActive + IDLE_LIMIT_MS;
    if (Date.now() < idleUntil) return this.ctx.storage.setAlarm(idleUntil);
    for (const ws of this.ctx.getWebSockets()) ws.close(1000, "match expired");
    this.meta = null;
    this.game = null;
    await this.ctx.storage.deleteAll();
  }

  private join(ws: WebSocket, m: Record<string, unknown>): void {
    const meta = this.meta!;
    if (ws.deserializeAttachment() !== null) return fail(ws, "already joined");
    let seat = typeof m.token === "string" ? meta.players.findIndex((p) => p.token === m.token) : -1;
    if (seat < 0) {
      const name = text(m.name, 32);
      if (!name) return fail(ws, "a name is needed");
      if (meta.started) return fail(ws, "the match has started");
      if (meta.players.length >= meta.seats) return fail(ws, "the match is full");
      seat = meta.players.push({ name, token: randomId(16) }) - 1;
      this.saveNow();
    } else {
      // The newest link wins; the old one may be a dead connection.
      for (const other of this.ctx.getWebSockets()) {
        if (other !== ws && other.deserializeAttachment() === seat) other.close(1000, "replaced");
      }
    }
    ws.serializeAttachment(seat);
    send(ws, { t: "joined", seat, token: meta.players[seat]!.token, players: this.names(), started: meta.started });
    this.broadcast({ t: "players", players: this.names() });

    if (meta.started) {
      if (m.have === meta.version) send(ws, { t: "same", v: meta.version });
      else this.sendView(ws, seat);
    } else if (meta.players.length === meta.seats) {
      this.start(ws);
    }
  }

  private start(ws: WebSocket): void {
    const meta = this.meta!;
    if (meta.started) return fail(ws, "already started");
    const game = new Game();
    if (!game.start(meta.players.length)) return fail(ws, "not enough players");
    this.game = game;
    meta.started = true;
    this.changed();
  }

  private changed(): void {
    const meta = this.meta!;
    ++meta.version;
    meta.lastActive = Date.now();
    // Save before telling anyone, except when moves come faster than once a
    // second. Those share one write, to stay within the daily write limit.
    // A crash then loses at most the last second.
    const wait = this.lastSave + SAVE_INTERVAL_MS - Date.now();
    if (wait <= 0 || this.game?.finished) this.saveNow();
    else this.saveTimer ??= setTimeout(() => this.saveNow(), wait);
    for (const ws of this.ctx.getWebSockets()) {
      const seat = ws.deserializeAttachment() as number | null;
      if (seat !== null) this.sendView(ws, seat);
    }
  }

  private saveNow(): void {
    if (this.saveTimer !== null) clearTimeout(this.saveTimer);
    this.saveTimer = null;
    this.lastSave = Date.now();
    this.ctx.storage.sql.exec(
      "INSERT OR REPLACE INTO match (id, meta, state) VALUES (1, ?, ?)",
      JSON.stringify(this.meta),
      this.game?.save().buffer ?? null,
    );
  }

  private sendView(ws: WebSocket, seat: number): void {
    if (!this.game) return fail(ws, "not started");
    const view = this.game.view(seat);
    send(ws, { t: "view", v: this.meta!.version, hash: hashText(view), view });
  }

  private names(): string[] {
    return this.meta!.players.map((p) => p.name);
  }

  private broadcast(message: object): void {
    for (const ws of this.ctx.getWebSockets()) {
      if (ws.deserializeAttachment() !== null) send(ws, message);
    }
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
    // The link is closing. The player gets the current view on reconnect.
  }
}

function fail(ws: WebSocket, why: string): void {
  send(ws, { t: "error", why });
}

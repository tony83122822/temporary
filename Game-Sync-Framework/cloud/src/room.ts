// Introduces players to a host so they can open a direct link.
// Game data never passes through here.
//
// Host to server (JSON):
//   {t:"signal", to, data}           passed to that client
//   {t:"status", players}            send only when it changes, or every 5 minutes
//   {t:"relayUsed", client, bytes}   total received by a relayed client
//   {t:"allowRelay", code}           lets players of this room use Cloudflare's relay
//   {t:"close"}                      the session is over
// Client to server:
//   {t:"signal", data}               passed to the host
//   {t:"relay"}                      no direct link, and no other player to go through
// Server to both:
//   {t:"welcome", id?, room?, key?, ice}  {t:"joining", from}  {t:"signal", from?, data}
//   {t:"relay", ok, ice?, why?}  {t:"gone", from}  {t:"relayAllowed", ok}
import { DurableObject } from "cloudflare:workers";
import { type Env, parseMessage, randomId, text } from "./env";
import { type IceServer, isRelayCode } from "./relay";

interface Meta {
  id: string;
  hostKey: string;
  game: string;
  name: string;
  players: number;
  maxPlayers: number;
  listed: boolean;
  relayAllowed: boolean;
}
type Peer = { role: "host" } | { role: "client"; id: string; messages: number; relayed: boolean };

const STUN: IceServer[] = [{ urls: "stun:stun.cloudflare.com:3478" }];
const HOST_GRACE_MS = 60 * 1000;
const MAX_MESSAGE = 16 * 1024;
const MAX_CLIENT_MESSAGES = 200;
const MAX_WAITING_CLIENTS = 16;

export class Room extends DurableObject<Env> {
  private meta: Meta | null = null;

  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair("ping", "pong"));
    ctx.storage.sql.exec("CREATE TABLE IF NOT EXISTS room (id INTEGER PRIMARY KEY, meta TEXT NOT NULL)");
    const row = ctx.storage.sql.exec<{ meta: string }>("SELECT meta FROM room").toArray()[0];
    if (row) this.meta = JSON.parse(row.meta) as Meta;
  }

  async create(id: string, game: string, name: string, maxPlayers: number, listed: boolean): Promise<string> {
    const hostKey = randomId(16);
    this.meta = { id, hostKey, game, name, players: 1, maxPlayers, listed, relayAllowed: false };
    this.save();
    // Removed unless the host connects in time.
    await this.ctx.storage.setAlarm(Date.now() + HOST_GRACE_MS);
    return hostKey;
  }

  override async fetch(request: Request): Promise<Response> {
    if (!this.meta) return new Response("No such room", { status: 404 });
    const url = new URL(request.url);
    const key = url.searchParams.get("key");
    const { 0: client, 1: server } = new WebSocketPair();

    if (key !== null) {
      if (key !== this.meta.hostKey) return new Response("Wrong host key", { status: 403 });
      for (const old of this.ctx.getWebSockets("host")) old.close(1000, "replaced");
      this.ctx.acceptWebSocket(server, ["host"]);
      server.serializeAttachment({ role: "host" } satisfies Peer);
      await this.ctx.storage.deleteAlarm();
      await this.publish();
      send(server, { t: "welcome", room: this.meta.id, key, ice: STUN });
    } else {
      const host = this.host();
      if (!host) return new Response("The host is offline", { status: 409 });
      if (this.ctx.getWebSockets("client").length >= MAX_WAITING_CLIENTS) return new Response("Busy", { status: 429 });
      const id = randomId(8);
      this.ctx.acceptWebSocket(server, ["client", id]);
      server.serializeAttachment({ role: "client", id, messages: 0, relayed: false } satisfies Peer);
      send(server, { t: "welcome", id, ice: STUN });
      send(host, { t: "joining", from: id });
    }
    return new Response(null, { status: 101, webSocket: client });
  }

  override async webSocketMessage(ws: WebSocket, raw: string | ArrayBuffer): Promise<void> {
    const m = parseMessage(raw, MAX_MESSAGE);
    const peer = ws.deserializeAttachment() as Peer;
    if (!m || !this.meta) return ws.close(1008, "bad message");

    if (peer.role === "client") {
      if (++peer.messages > MAX_CLIENT_MESSAGES) return ws.close(1008, "too many messages");
      ws.serializeAttachment(peer);
      const host = this.host();
      if (m.t === "signal" && host) {
        send(host, { t: "signal", from: peer.id, data: m.data });
      } else if (m.t === "relay" && !peer.relayed) {
        peer.relayed = true;
        ws.serializeAttachment(peer);
        const result = this.meta.relayAllowed
          ? await this.lobby().issueRelay(this.meta.id, peer.id)
          : ({ ok: false, why: "the host has not turned on the relay" } as const);
        send(ws, result.ok ? { t: "relay", ok: true, ice: result.iceServers } : { t: "relay", ok: false, why: result.why });
      }
      return;
    }

    switch (m.t) {
      case "signal": {
        const to = text(m.to, 32);
        const target = to ? this.ctx.getWebSockets(to)[0] : undefined;
        if (target) send(target, { t: "signal", data: m.data });
        break;
      }
      case "status":
        if (typeof m.players === "number" && Number.isInteger(m.players) && m.players >= 1 && m.players <= this.meta.maxPlayers) {
          if (m.players !== this.meta.players) {
            this.meta.players = m.players;
            this.save();
          }
          await this.publish();
        }
        break;
      case "relayUsed": {
        const client = text(m.client, 32);
        if (client && typeof m.bytes === "number") await this.lobby().reportRelay(this.meta.id, client, m.bytes);
        break;
      }
      case "allowRelay": {
        const ok = await isRelayCode(this.env, m.code);
        if (ok && this.meta) {
          this.meta.relayAllowed = true;
          this.save();
        }
        send(ws, { t: "relayAllowed", ok });
        break;
      }
      case "close":
        await this.remove("the host closed the session");
        break;
    }
  }

  override async webSocketClose(ws: WebSocket): Promise<void> {
    const peer = ws.deserializeAttachment() as Peer;
    if (!this.meta) return;
    if (peer.role === "client") {
      const host = this.host();
      if (host) send(host, { t: "gone", from: peer.id });
    } else if (!this.host(ws)) {
      // Direct links keep working. New players cannot join until the host is
      // back, and the room goes away if it does not return.
      await this.ctx.storage.setAlarm(Date.now() + HOST_GRACE_MS);
    }
  }

  override async alarm(): Promise<void> {
    if (!this.host()) await this.remove("the host left");
  }

  private async remove(why: string): Promise<void> {
    const meta = this.meta;
    this.meta = null;
    for (const ws of this.ctx.getWebSockets()) ws.close(1000, why);
    await this.ctx.storage.deleteAlarm();
    await this.ctx.storage.deleteAll();
    if (meta?.listed) await this.lobby().removeRoom(meta.id);
  }

  private async publish(): Promise<void> {
    if (!this.meta?.listed) return;
    const { id, game, name, players, maxPlayers } = this.meta;
    await this.lobby().putRoom({ id, game, name, players, maxPlayers });
  }

  private save(): void {
    this.ctx.storage.sql.exec("INSERT OR REPLACE INTO room (id, meta) VALUES (1, ?)", JSON.stringify(this.meta));
  }

  private host(except?: WebSocket): WebSocket | undefined {
    return this.ctx.getWebSockets("host").find((ws) => ws !== except && ws.readyState === WebSocket.OPEN);
  }

  private lobby() {
    return this.env.LOBBY.get(this.env.LOBBY.idFromName("main"));
  }
}

function send(ws: WebSocket, message: object): void {
  try {
    ws.send(JSON.stringify(message));
  } catch {
    // The link is closing.
  }
}

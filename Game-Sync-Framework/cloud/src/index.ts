// HTTP entry point.
//
//   GET  /rooms?game=ID          open player-hosted rooms
//   WS   /rooms/new?game=ID&name=NAME&max=N[&unlisted]
//                                opens a room and becomes its host
//   WS   /rooms/ID?key=HOSTKEY   the host's link after a break
//   WS   /rooms/ID               a joining player's link
//   POST /matches                {seats} -> {match}
//   WS   /matches/ID             a cloud-hosted match
//   GET  /relay                  the relay's state and use
//   POST /relay/stop             {code} -> stops the relay and deletes its key
import { type Env, randomId, text } from "./env";
import { isRelayCode, relayIsConfigured } from "./relay";

export { Lobby } from "./lobby";
export { Match } from "./match";
export { Room } from "./room";

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
};

function reply(body: object, status = 200): Response {
  return Response.json(body, { status, headers: CORS });
}

async function readJson(request: Request): Promise<Record<string, unknown>> {
  if (Number(request.headers.get("Content-Length") ?? 0) > 1024) return {};
  const value: unknown = await request.json().catch(() => null);
  return typeof value === "object" && value !== null ? (value as Record<string, unknown>) : {};
}

export default {
  async fetch(request, env): Promise<Response> {
    if (request.method === "OPTIONS") return new Response(null, { headers: CORS });
    const url = new URL(request.url);
    const [, kind, id, extra] = url.pathname.split("/");
    if (extra !== undefined || (kind !== "rooms" && kind !== "matches" && kind !== "relay")) return reply({ error: "not found" }, 404);

    if (kind === "relay") {
      const lobby = env.LOBBY.get(env.LOBBY.idFromName("main"));
      if (!id && request.method === "GET") return reply(await lobby.relayStatus());
      if (id !== "stop" || request.method !== "POST") return reply({ error: "not found" }, 404);
      if (!(await isRelayCode(env, (await readJson(request)).code))) return reply({ error: "wrong code" }, 403);
      await lobby.stopRelay();
      return reply(await lobby.relayStatus());
    }

    if (kind === "rooms" && id === "new") {
      if (request.headers.get("Upgrade") !== "websocket") return reply({ error: "a WebSocket is needed" }, 426);
      const game = text(url.searchParams.get("game"), 32);
      const name = text(url.searchParams.get("name"), 64);
      const max = Number(url.searchParams.get("max"));
      if (!game || !name || !Number.isInteger(max) || max < 2 || max > 16) {
        return reply({ error: "game, name and max (2 to 16) are needed" }, 400);
      }
      const room = randomId(8);
      const stub = env.ROOM.get(env.ROOM.idFromName(room));
      const key = await stub.create(room, game, name, max, !url.searchParams.has("unlisted"));
      return stub.fetch(new Request(`${url.origin}/rooms/${room}?key=${key}`, request));
    }

    if (id) {
      if (!/^[0-9a-f]{16}$/.test(id)) return reply({ error: "not found" }, 404);
      if (request.headers.get("Upgrade") !== "websocket") return reply({ error: "a WebSocket is needed" }, 426);
      return kind === "rooms"
        ? env.ROOM.get(env.ROOM.idFromName(id)).fetch(request)
        : env.MATCH.get(env.MATCH.idFromName(id)).fetch(request);
    }

    if (kind === "matches" && request.method === "POST") {
      const { seats } = await readJson(request);
      const match = randomId(8);
      const made = typeof seats === "number" && (await env.MATCH.get(env.MATCH.idFromName(match)).create(seats));
      return made ? reply({ match }, 201) : reply({ error: "unsuitable number of seats" }, 400);
    }

    if (kind === "rooms" && request.method === "GET") {
      const game = text(url.searchParams.get("game"), 32);
      if (!game) return reply({ error: "game is needed" }, 400);
      return reply({ rooms: await env.LOBBY.get(env.LOBBY.idFromName("main")).listRooms(game) });
    }

    return reply({ error: "not found" }, 404);
  },

  // Every five minutes. The watch goes on while a relay key is set up, so a
  // leaked key is noticed even when nobody is playing.
  async scheduled(_event, env): Promise<void> {
    if (relayIsConfigured(env)) await env.LOBBY.get(env.LOBBY.idFromName("main")).checkRelay();
  },
} satisfies ExportedHandler<Env>;

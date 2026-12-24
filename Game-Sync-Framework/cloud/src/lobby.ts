// The single list of open rooms, and the gatekeeper for the relay.
import { DurableObject } from "cloudflare:workers";
import type { Env } from "./env";
import { CHECK_INTERVAL_MS, RelayGuard, type RelayResult } from "./relay";

export type RoomInfo = {
  id: string;
  game: string;
  name: string;
  players: number;
  maxPlayers: number;
};

/** A room that has not been refreshed for this long is hidden, then removed. */
const STALE_MS = 15 * 60 * 1000;
const MAX_ROOMS = 1000;

export class Lobby extends DurableObject<Env> {
  private readonly relay: RelayGuard;

  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    ctx.storage.sql.exec(`CREATE TABLE IF NOT EXISTS rooms (
      id TEXT PRIMARY KEY, game TEXT NOT NULL, name TEXT NOT NULL,
      players INTEGER NOT NULL, max_players INTEGER NOT NULL, updated INTEGER NOT NULL)`);
    this.relay = new RelayGuard(ctx.storage.sql, env);
  }

  async putRoom(room: RoomInfo): Promise<boolean> {
    const sql = this.ctx.storage.sql;
    const now = Date.now();
    sql.exec("DELETE FROM rooms WHERE updated < ?", now - STALE_MS);
    if (sql.exec<{ n: number }>("SELECT COUNT(*) AS n FROM rooms WHERE id != ?", room.id).one().n >= MAX_ROOMS) return false;
    sql.exec(
      "INSERT OR REPLACE INTO rooms (id, game, name, players, max_players, updated) VALUES (?, ?, ?, ?, ?, ?)",
      room.id, room.game, room.name, room.players, room.maxPlayers, now,
    );
    return true;
  }

  async removeRoom(id: string): Promise<void> {
    this.ctx.storage.sql.exec("DELETE FROM rooms WHERE id = ?", id);
  }

  async listRooms(game: string): Promise<RoomInfo[]> {
    return this.ctx.storage.sql
      .exec<RoomInfo>(
        `SELECT id, game, name, players, max_players AS maxPlayers FROM rooms
         WHERE game = ? AND updated >= ? ORDER BY updated DESC LIMIT 100`,
        game, Date.now() - STALE_MS)
      .toArray();
  }

  async issueRelay(room: string, client: string): Promise<RelayResult> {
    const result = await this.relay.issue(room, client);
    if (result.ok && (await this.ctx.storage.getAlarm()) === null) {
      await this.ctx.storage.setAlarm(Date.now() + CHECK_INTERVAL_MS);
    }
    return result;
  }

  async reportRelay(room: string, client: string, bytes: number): Promise<void> {
    await this.relay.report(room, client, bytes);
  }

  override async alarm(): Promise<void> {
    if (await this.relay.check()) await this.ctx.storage.setAlarm(Date.now() + CHECK_INTERVAL_MS);
  }
}

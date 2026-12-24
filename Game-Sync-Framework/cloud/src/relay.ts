// Keeps use of Cloudflare's relay (TURN) inside the free allowance.
//
// Cloudflare has no hard stop for this service, so access is only given out
// while there is clearly room left, and never when usage cannot be checked.
import type { Env } from "./env";

export interface IceServer {
  urls: string | string[];
  username?: string;
  credential?: string;
}
export type RelayResult = { ok: true; iceServers: IceServer[] } | { ok: false; why: string };

const GB = 1e9;
const CREDENTIAL_SECONDS = 3600;
/** Usage set aside for each credential. A normal player needs about 25 MB an hour. */
const CREDENTIAL_BYTES = 200e6;
const USAGE_MAX_AGE_MS = 10 * 60 * 1000;
export const CHECK_INTERVAL_MS = 5 * 60 * 1000;
const MAX_ACTIVE_PER_ROOM = 8;

// Counts every TURN key in the account, because they share one allowance.
const USAGE_QUERY = `query ($account: string!, $from: Date!, $to: Date!) {
  viewer {
    accounts(filter: { accountTag: $account }) {
      callsTurnUsageAdaptiveGroups(limit: 10000, filter: { date_geq: $from, date_leq: $to }) {
        dimensions { username }
        sum { egressBytes }
      }
    }
  }
}`;

interface UsageResponse {
  data?: {
    viewer?: {
      accounts?: {
        callsTurnUsageAdaptiveGroups?: { dimensions: { username: string }; sum: { egressBytes: number } }[];
      }[];
    };
  } | null;
  errors?: unknown[] | null;
}

export class RelayGuard {
  constructor(
    private readonly sql: SqlStorage,
    private readonly env: Env,
  ) {
    sql.exec(`CREATE TABLE IF NOT EXISTS relay_usage (
      month TEXT PRIMARY KEY, cloudflare INTEGER NOT NULL, checked_at INTEGER NOT NULL)`);
    sql.exec(`CREATE TABLE IF NOT EXISTS relay_access (
      username TEXT PRIMARY KEY, room TEXT NOT NULL, client TEXT NOT NULL, month TEXT NOT NULL,
      expires INTEGER NOT NULL, reported INTEGER NOT NULL DEFAULT 0, revoked INTEGER NOT NULL DEFAULT 0)`);
  }

  async issue(room: string, client: string): Promise<RelayResult> {
    const { TURN_KEY_ID: key, TURN_KEY_API_TOKEN: token } = this.env;
    if (this.env.RELAY_ENABLED !== "true" || !key || !token) return { ok: false, why: "relay is turned off" };
    if (!(await this.usageIsFresh())) return { ok: false, why: "relay usage could not be checked" };

    // From here to the reservation there must be no await, so two requests
    // cannot both take the last of the allowance.
    const now = Date.now();
    const active = this.sql
      .exec<{ n: number }>("SELECT COUNT(*) AS n FROM relay_access WHERE room = ? AND expires > ? AND revoked = 0", room, now)
      .one().n;
    if (active >= MAX_ACTIVE_PER_ROOM) return { ok: false, why: "too many relayed players in this room" };
    if (this.committed(now) + CREDENTIAL_BYTES > this.limit()) return { ok: false, why: "monthly relay limit reached" };
    const placeholder = `pending-${crypto.randomUUID()}`;
    this.sql.exec(
      "INSERT INTO relay_access (username, room, client, month, expires) VALUES (?, ?, ?, ?, ?)",
      placeholder, room, client, monthOf(now), now + CREDENTIAL_SECONDS * 1000,
    );

    try {
      const response = await fetch(`https://rtc.live.cloudflare.com/v1/turn/keys/${key}/credentials/generate-ice-servers`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ ttl: CREDENTIAL_SECONDS, customIdentifier: room }),
      });
      if (!response.ok) throw new Error(`status ${response.status}`);
      const { iceServers } = await response.json<{ iceServers: IceServer[] }>();
      const username = iceServers.find((s) => s.username)?.username;
      if (!username) throw new Error("no username in the reply");
      this.sql.exec("UPDATE relay_access SET username = ? WHERE username = ?", username, placeholder);
      return { ok: true, iceServers };
    } catch (error) {
      console.error("relay access request failed:", error);
      this.sql.exec("DELETE FROM relay_access WHERE username = ?", placeholder);
      return { ok: false, why: "relay is unavailable" };
    }
  }

  /** The host reports how much a relayed client has received in total. */
  async report(room: string, client: string, bytes: number): Promise<void> {
    if (!Number.isSafeInteger(bytes) || bytes < 0) return;
    const newest = this.sql
      .exec<{ username: string }>(
        "SELECT username FROM relay_access WHERE room = ? AND client = ? ORDER BY expires DESC LIMIT 1", room, client)
      .toArray()[0];
    if (!newest) return;
    this.sql.exec("UPDATE relay_access SET reported = MAX(reported, ?) WHERE username = ?", bytes, newest.username);
    if (bytes > CREDENTIAL_BYTES) await this.revoke(newest.username);
  }

  /** Re-reads usage and cuts off anything over its limit. Returns whether to check again. */
  async check(): Promise<boolean> {
    if (this.env.RELAY_ENABLED !== "true") return false;
    const byUser = await this.refreshUsage();
    const now = Date.now();
    const active = this.sql
      .exec<{ username: string; reported: number }>("SELECT username, reported FROM relay_access WHERE expires > ? AND revoked = 0", now)
      .toArray();
    const overall = this.used(now) >= this.limit();
    for (const a of active) {
      if (overall || Math.max(a.reported, byUser?.get(a.username) ?? 0) > CREDENTIAL_BYTES) await this.revoke(a.username);
    }
    const lastMonth = monthOf(now - 40 * 86400_000);
    this.sql.exec("DELETE FROM relay_access WHERE month <= ?", lastMonth);
    this.sql.exec("DELETE FROM relay_usage WHERE month <= ?", lastMonth);
    return active.length > 0;
  }

  private limit(): number {
    const gb = Number(this.env.RELAY_MONTHLY_LIMIT_GB);
    return Number.isFinite(gb) && gb > 0 ? Math.min(gb, 900) * GB : 0;
  }

  /** The higher of our own count and Cloudflare's. */
  private used(now: number): number {
    const month = monthOf(now);
    const reported = this.sql
      .exec<{ n: number }>("SELECT COALESCE(SUM(reported), 0) AS n FROM relay_access WHERE month = ?", month).one().n;
    const cloudflare = this.sql
      .exec<{ n: number }>("SELECT COALESCE(MAX(cloudflare), 0) AS n FROM relay_usage WHERE month = ?", month).one().n;
    return Math.max(reported, cloudflare);
  }

  /** Use so far, plus what credentials still in use may add. */
  private committed(now: number): number {
    const active = this.sql
      .exec<{ n: number }>("SELECT COUNT(*) AS n FROM relay_access WHERE expires > ?", now).one().n;
    return this.used(now) + active * CREDENTIAL_BYTES;
  }

  private async usageIsFresh(): Promise<boolean> {
    const now = Date.now();
    const row = this.sql
      .exec<{ checked_at: number }>("SELECT checked_at FROM relay_usage WHERE month = ?", monthOf(now)).toArray()[0];
    if (row && now - row.checked_at < USAGE_MAX_AGE_MS) return true;
    return (await this.refreshUsage()) !== null;
  }

  private async refreshUsage(): Promise<Map<string, number> | null> {
    const { CF_ACCOUNT_ID: account, CF_ANALYTICS_TOKEN: token } = this.env;
    if (!account || !token) return null;
    const now = Date.now();
    const month = monthOf(now);
    try {
      const response = await fetch("https://api.cloudflare.com/client/v4/graphql", {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({
          query: USAGE_QUERY,
          variables: { account, from: `${month}-01`, to: new Date(now).toISOString().slice(0, 10) },
        }),
      });
      const body = await response.json<UsageResponse>();
      const groups = body.data?.viewer?.accounts?.[0]?.callsTurnUsageAdaptiveGroups;
      if (!response.ok || body.errors?.length || !groups) throw new Error(`status ${response.status}`);
      const byUser = new Map(groups.map((g) => [g.dimensions.username, g.sum.egressBytes]));
      let total = 0;
      for (const bytes of byUser.values()) total += bytes;
      // Usage within a month never goes down, so keep the highest figure seen.
      this.sql.exec(
        `INSERT INTO relay_usage (month, cloudflare, checked_at) VALUES (?, ?, ?)
         ON CONFLICT (month) DO UPDATE SET cloudflare = MAX(cloudflare, excluded.cloudflare), checked_at = excluded.checked_at`,
        month, total, now,
      );
      return byUser;
    } catch (error) {
      console.error("relay usage check failed:", error);
      return null;
    }
  }

  private async revoke(username: string): Promise<void> {
    if (username.startsWith("pending-")) return;
    try {
      const response = await fetch(
        `https://rtc.live.cloudflare.com/v1/turn/keys/${this.env.TURN_KEY_ID}/credentials/${encodeURIComponent(username)}/revoke`,
        { method: "POST", headers: { Authorization: `Bearer ${this.env.TURN_KEY_API_TOKEN}` } },
      );
      if (!response.ok) throw new Error(`status ${response.status}`);
      this.sql.exec("UPDATE relay_access SET revoked = 1 WHERE username = ?", username);
    } catch (error) {
      console.error("relay access could not be revoked:", error); // the next check tries again
    }
  }
}

function monthOf(ms: number): string {
  return new Date(ms).toISOString().slice(0, 7);
}

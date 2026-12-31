// Keeps use of Cloudflare's relay (TURN) inside the free allowance.
//
// Cloudflare charges for relay traffic above 1,000 GB a month and has no hard
// stop for it. So access is given out only while there is clearly room left and
// everything below works. Any stop (a limit, unknown traffic, usage that cannot
// be read, or by hand) deletes every TURN key and SFU app in the account, not
// only this service's, since they all spend the same allowance.
//
// What Cloudflare guarantees, and this relies on: traffic is not billed after a
// credential expires. Revoking and deleting are NOT immediate: tried on the live
// service on 2027-01-01, a revoked credential and then a deleted key still opened
// relays 30 seconds later and open connections carried on. Only the expiry,
// CREDENTIAL_SECONDS, bounds what a player already on the relay can use.
import type { Env } from "./env";

export interface IceServer {
  urls: string | string[];
  username?: string;
  credential?: string;
}
export type RelayResult = { ok: true; iceServers: IceServer[] } | { ok: false; why: string };
export type RelayStatus = {
  state: "off" | "on" | "stopped";
  why: string;
  keyDeleted: boolean;
  monthGB: number;
  monthLimitGB: number;
  todayGB: number;
  dayLimitGB: number;
  active: number;
  checkedAt: number;
};

const GB = 1e9;
const CREDENTIAL_SECONDS = 3600;
/** Usage set aside for each credential. A normal player needs about 25 MB an hour. */
const CREDENTIAL_BYTES = 200e6;
/** The usage check runs every five minutes (see wrangler.jsonc). */
const USAGE_MAX_AGE_MS = 10 * 60 * 1000;
/** Without a reading for this long, players already on the relay are cut off. */
const BLIND_MS = 15 * 60 * 1000;
const MAX_ACTIVE_PER_ROOM = 8;
const MAX_ACTIVE = 10;
/** No setting can raise the monthly limit above this: half the free allowance. */
const HIGHEST_MONTHLY_GB = 500;
/** Traffic by credentials this service did not give out means the key has leaked. */
const UNKNOWN_BYTES = 1 * GB;
const REQUEST_MS = 10_000;

// The totals cover every TURN key in the account, because they share one allowance.
const USAGE_QUERY = `query ($account: string!, $from: Date!, $today: Date!) {
  viewer {
    accounts(filter: { accountTag: $account }) {
      month: callsTurnUsageAdaptiveGroups(limit: 1, filter: { date_geq: $from, date_leq: $today }) { sum { egressBytes } }
      today: callsTurnUsageAdaptiveGroups(limit: 1, filter: { date_geq: $today, date_leq: $today }) { sum { egressBytes } }
      users: callsTurnUsageAdaptiveGroups(limit: 10000, orderBy: [sum_egressBytes_DESC], filter: { date_geq: $from, date_leq: $today }) {
        dimensions { username }
        sum { egressBytes }
      }
    }
  }
}`;

type Group = { dimensions?: { username: string }; sum: { egressBytes: number } };
interface UsageResponse {
  data?: { viewer?: { accounts?: { month?: Group[]; today?: Group[]; users?: Group[] }[] } } | null;
  errors?: unknown[] | null;
}

/** Whether the relay is set up at all, so its use must be watched. */
export function relayIsConfigured(env: Env): boolean {
  return Boolean(env.TURN_KEY_ID && env.TURN_KEY_API_TOKEN && env.CF_ACCOUNT_ID && env.RELAY_API_TOKEN);
}

/** Whether this is the code that lets a host use the relay, or stop it. */
export async function isRelayCode(env: Env, given: unknown): Promise<boolean> {
  const code = env.RELAY_HOST_CODE;
  if (!code || code.length < 16 || typeof given !== "string") return false;
  const digest = (s: string) => crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  const [a, b] = await Promise.all([digest(code), digest(given)]);
  return crypto.subtle.timingSafeEqual(a, b);
}

export class RelayGuard {
  constructor(
    private readonly sql: SqlStorage,
    private readonly env: Env,
  ) {
    sql.exec(`CREATE TABLE IF NOT EXISTS relay_usage (
      day TEXT PRIMARY KEY, today INTEGER NOT NULL, month INTEGER NOT NULL, checked_at INTEGER NOT NULL)`);
    sql.exec(`CREATE TABLE IF NOT EXISTS relay_access (
      username TEXT PRIMARY KEY, room TEXT NOT NULL, client TEXT NOT NULL, day TEXT NOT NULL,
      expires INTEGER NOT NULL, reported INTEGER NOT NULL DEFAULT 0, revoked INTEGER NOT NULL DEFAULT 0)`);
    // One row per TURN key. A stop lasts for the life of the key, so only
    // setting up a new key by hand turns the relay on again.
    sql.exec(`CREATE TABLE IF NOT EXISTS relay_key (
      id TEXT PRIMARY KEY, tested INTEGER NOT NULL DEFAULT 0, stopped TEXT, deleted INTEGER NOT NULL DEFAULT 0)`);
    // When reading the usage started to fail; empty while it works.
    sql.exec("CREATE TABLE IF NOT EXISTS relay_blind (since INTEGER NOT NULL)");
  }

  async issue(room: string, client: string): Promise<RelayResult> {
    const off = this.whyOff();
    if (off) return { ok: false, why: off };
    if (!(await this.stopWorks())) return { ok: false, why: "relay is off: its emergency stop does not work" };
    if (!this.usageIsFresh()) await this.check();
    if (!this.usageIsFresh()) return { ok: false, why: "relay usage could not be checked" };

    // From here to the reservation there must be no await, so two requests
    // cannot both take the last of the allowance.
    const now = Date.now();
    if (this.stopped()) return { ok: false, why: "relay is stopped" };
    if (this.active(now).filter((a) => a.room === room).length >= MAX_ACTIVE_PER_ROOM) {
      return { ok: false, why: "too many relayed players in this room" };
    }
    // Revoked credentials count until they expire, in case they still work.
    const unexpired = this.sql.exec<{ n: number }>("SELECT COUNT(*) AS n FROM relay_access WHERE expires > ?", now).one().n;
    if (unexpired >= MAX_ACTIVE) return { ok: false, why: "too many relayed players" };
    const used = this.used(now);
    const reserved = (unexpired + 1) * CREDENTIAL_BYTES;
    if (used.month + reserved > this.monthLimit()) return { ok: false, why: "monthly relay limit reached" };
    if (used.today + reserved > this.dayLimit()) return { ok: false, why: "daily relay limit reached" };
    const placeholder = `pending-${crypto.randomUUID()}`;
    this.sql.exec(
      "INSERT INTO relay_access (username, room, client, day, expires) VALUES (?, ?, ?, ?, ?)",
      placeholder, room, client, dayOf(now), now + CREDENTIAL_SECONDS * 1000,
    );

    try {
      const response = await this.turn("generate-ice-servers", { ttl: CREDENTIAL_SECONDS, customIdentifier: room });
      if (!response.ok) {
        console.error("relay access refused: status", response.status);
        this.sql.exec("DELETE FROM relay_access WHERE username = ?", placeholder);
        return { ok: false, why: "relay is unavailable" };
      }
      const { iceServers } = await response.json<{ iceServers: IceServer[] }>();
      const username = iceServers.find((s) => s.username)?.username;
      if (!username) throw new Error("no username in the reply");
      this.sql.exec("UPDATE relay_access SET username = ? WHERE username = ?", username, placeholder);
      if (this.stopped()) {
        await this.revoke(username);
        return { ok: false, why: "relay is stopped" };
      }
      return { ok: true, iceServers };
    } catch (error) {
      // The credential may exist, so its reservation stays until it would expire.
      console.error("relay access request failed:", error);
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
    await this.enforceLimits();
  }

  /** Re-reads usage and enforces every limit. Runs while a key is set up, even with the relay off. */
  async check(): Promise<void> {
    if (!relayIsConfigured(this.env)) return;
    const byUser = await this.refreshUsage();
    const now = Date.now();
    let leaked = false;
    if (byUser) this.sql.exec("DELETE FROM relay_blind");
    else this.sql.exec("INSERT INTO relay_blind (since) SELECT ? WHERE NOT EXISTS (SELECT 1 FROM relay_blind)", now);
    const blindSince = this.sql.exec<{ since: number }>("SELECT since FROM relay_blind").toArray()[0]?.since;
    if (blindSince !== undefined && now - blindSince > BLIND_MS) await this.stop("usage could not be read");
    if (byUser) {
      const known = new Set(this.sql.exec<{ username: string }>("SELECT username FROM relay_access").toArray().map((r) => r.username));
      let unknown = 0;
      for (const [username, bytes] of byUser) if (!known.has(username)) unknown += bytes;
      leaked = unknown > UNKNOWN_BYTES;
      if (leaked) await this.stop("traffic from access this service did not give out");
    }
    await this.enforceLimits();
    if (this.stopped()) await this.finishStop();
    // Asked again on every check, so a key made after the stop is caught.
    if (leaked || this.limitPassed()) await this.deleteOthers();

    const cutAll = this.whyOff() !== null || now - this.lastCheck() > BLIND_MS;
    for (const a of this.active(now)) {
      if (cutAll || Math.max(a.reported, byUser?.get(a.username) ?? 0) > CREDENTIAL_BYTES) await this.revoke(a.username);
    }
    const old = dayOf(now - 70 * 86400_000);
    this.sql.exec("DELETE FROM relay_access WHERE day < ?", old);
    this.sql.exec("DELETE FROM relay_usage WHERE day < ?", old);
  }

  /** The hard stop: no more access, everyone cut off, and every key deleted. */
  async stop(why: string): Promise<void> {
    const key = this.env.TURN_KEY_ID;
    if (!key || this.stopped()) return;
    console.error("relay stopped:", why);
    this.sql.exec("INSERT INTO relay_key (id, stopped) VALUES (?, ?) ON CONFLICT (id) DO UPDATE SET stopped = excluded.stopped", key, why);
    await this.finishStop();
  }

  status(): RelayStatus {
    const now = Date.now();
    const used = this.used(now);
    const key = this.key();
    const off = this.whyOff();
    return {
      state: key?.stopped ? "stopped" : off ? "off" : "on",
      why: key?.stopped ?? off ?? "",
      keyDeleted: key?.deleted === 1,
      monthGB: used.month / GB,
      monthLimitGB: this.monthLimit() / GB,
      todayGB: used.today / GB,
      dayLimitGB: this.dayLimit() / GB,
      active: this.active(now).length,
      checkedAt: this.lastCheck(),
    };
  }

  private whyOff(): string | null {
    if (this.env.RELAY_ENABLED !== "true") return "relay is turned off";
    if (!relayIsConfigured(this.env)) return "relay is not fully set up";
    if (this.monthLimit() === 0 || this.dayLimit() === 0) return "relay limits are not set";
    return this.stopped() ? "relay is stopped" : null;
  }

  private async enforceLimits(): Promise<void> {
    if (!relayIsConfigured(this.env)) return;
    const why = this.limitPassed();
    if (why) await this.stop(why);
  }

  private limitPassed(): string | null {
    const used = this.used(Date.now());
    // A limit that is missing or unreadable is not a reason to delete the key;
    // whyOff keeps the relay off.
    if (this.monthLimit() > 0 && used.month >= this.monthLimit()) return "monthly limit reached";
    if (this.dayLimit() > 0 && used.today >= this.dayLimit()) return "daily limit reached";
    return null;
  }

  /** Deletes every TURN key and SFU app but this service's own key. True once none is left to delete. */
  private async deleteOthers(): Promise<boolean> {
    let all = true;
    for (const kind of ["turn_keys", "sfu_apps"]) {
      try {
        const list = await this.manageKey("GET", undefined, kind);
        if (!list.ok) throw new Error(`status ${list.status}`);
        const { result } = await list.json<{ result: { uid: string }[] }>();
        for (const { uid } of result) {
          if (uid === this.env.TURN_KEY_ID) continue;
          const response = await this.manageKey("DELETE", undefined, `${kind}/${uid}`);
          if (response.ok || response.status === 404) console.error(`deleted from ${kind}:`, uid);
          else {
            all = false;
            console.error(`could not be deleted from ${kind}:`, uid, response.status);
          }
        }
      } catch (error) {
        all = false;
        console.error(`${kind} could not be cleared:`, error); // the next check tries again
      }
    }
    return all;
  }

  private monthLimit(): number {
    return Math.min(gigabytes(this.env.RELAY_MONTHLY_LIMIT_GB), HIGHEST_MONTHLY_GB * GB);
  }
  private dayLimit(): number {
    return Math.min(gigabytes(this.env.RELAY_DAILY_LIMIT_GB), this.monthLimit());
  }

  private key() {
    return this.sql
      .exec<{ tested: number; stopped: string | null; deleted: number }>(
        "SELECT tested, stopped, deleted FROM relay_key WHERE id = ?", this.env.TURN_KEY_ID ?? "")
      .toArray()[0];
  }
  private stopped(): boolean {
    return Boolean(this.key()?.stopped);
  }

  private active(now: number) {
    return this.sql
      .exec<{ username: string; room: string; reported: number }>(
        "SELECT username, room, reported FROM relay_access WHERE expires > ? AND revoked = 0", now)
      .toArray();
  }

  /** The higher of the hosts' count and Cloudflare's. */
  private used(now: number): { month: number; today: number } {
    const day = dayOf(now);
    const month = day.slice(0, 7);
    const reported = this.sql
      .exec<{ month: number; today: number }>(
        `SELECT COALESCE(SUM(reported), 0) AS month, COALESCE(SUM(CASE WHEN day = ? THEN reported END), 0) AS today
         FROM relay_access WHERE substr(day, 1, 7) = ?`, day, month).one();
    const cloudflare = this.sql
      .exec<{ month: number; today: number }>(
        `SELECT COALESCE(MAX(month), 0) AS month, COALESCE(MAX(CASE WHEN day = ? THEN today END), 0) AS today
         FROM relay_usage WHERE substr(day, 1, 7) = ?`, day, month).one();
    return { month: Math.max(reported.month, cloudflare.month), today: Math.max(reported.today, cloudflare.today) };
  }

  private lastCheck(): number {
    return this.sql.exec<{ at: number }>("SELECT COALESCE(MAX(checked_at), 0) AS at FROM relay_usage").one().at;
  }
  private usageIsFresh(): boolean {
    const now = Date.now();
    return this.sql
      .exec<{ n: number }>("SELECT COUNT(*) AS n FROM relay_usage WHERE day = ? AND checked_at > ?", dayOf(now), now - USAGE_MAX_AGE_MS)
      .one().n > 0;
  }

  private async refreshUsage(): Promise<Map<string, number> | null> {
    const now = Date.now();
    const day = dayOf(now);
    try {
      const response = await fetch("https://api.cloudflare.com/client/v4/graphql", {
        method: "POST",
        headers: { Authorization: `Bearer ${this.env.RELAY_API_TOKEN}`, "Content-Type": "application/json" },
        body: JSON.stringify({
          query: USAGE_QUERY,
          variables: { account: this.env.CF_ACCOUNT_ID, from: `${day.slice(0, 7)}-01`, today: day },
        }),
        signal: AbortSignal.timeout(REQUEST_MS),
      });
      const body = await response.json<UsageResponse>();
      const account = body.data?.viewer?.accounts?.[0];
      if (!response.ok || body.errors?.length || !account?.month || !account.today || !account.users) {
        throw new Error(`status ${response.status}`);
      }
      const sum = (groups: Group[]) => groups.reduce((n, g) => n + g.sum.egressBytes, 0);
      const byUser = new Map(account.users.map((g) => [g.dimensions?.username ?? "", g.sum.egressBytes]));
      const month = Math.max(sum(account.month), sum(account.users));
      const today = sum(account.today);
      if (!Number.isFinite(month) || !Number.isFinite(today)) throw new Error("usage is not a number");
      // Usage never goes down, so keep the highest figures seen.
      this.sql.exec(
        `INSERT INTO relay_usage (day, today, month, checked_at) VALUES (?, ?, ?, ?)
         ON CONFLICT (day) DO UPDATE SET today = MAX(today, excluded.today), month = MAX(month, excluded.month),
           checked_at = excluded.checked_at`,
        day, today, month, now,
      );
      return byUser;
    } catch (error) {
      console.error("relay usage check failed:", error);
      return null;
    }
  }

  /** Proves once per key that the API token may change the key, by naming it. */
  private async stopWorks(): Promise<boolean> {
    if (this.key()?.tested) return true;
    try {
      const response = await this.manageKey("PUT", { name: "game-sync relay" });
      if (!response.ok) throw new Error(`status ${response.status}`);
      this.sql.exec("INSERT INTO relay_key (id, tested) VALUES (?, 1) ON CONFLICT (id) DO UPDATE SET tested = 1", this.env.TURN_KEY_ID);
      return true;
    } catch (error) {
      console.error("the relay's emergency stop does not work:", error);
      return false;
    }
  }

  /** Repeated by every check until it has worked. */
  private async finishStop(): Promise<void> {
    if (!this.key()?.deleted) {
      let own = false;
      try {
        const response = await this.manageKey("DELETE");
        if (!response.ok && response.status !== 404) throw new Error(`status ${response.status}`);
        own = true;
      } catch (error) {
        console.error("the relay key could not be deleted:", error);
      }
      if ((await this.deleteOthers()) && own) {
        this.sql.exec("UPDATE relay_key SET deleted = 1 WHERE id = ?", this.env.TURN_KEY_ID);
      }
    }
    for (const a of this.active(Date.now())) await this.revoke(a.username);
  }

  private async revoke(username: string): Promise<void> {
    if (username.startsWith("pending-")) return;
    try {
      const response = await this.turn(`${encodeURIComponent(username)}/revoke`);
      // With its key deleted, a credential cannot be revoked and needs no revoking.
      if (!response.ok && !this.key()?.deleted) throw new Error(`status ${response.status}`);
      this.sql.exec("UPDATE relay_access SET revoked = 1 WHERE username = ?", username);
    } catch (error) {
      console.error("relay access could not be revoked:", error); // the next check tries again
    }
  }

  private turn(path: string, body?: object): Promise<Response> {
    return fetch(`https://rtc.live.cloudflare.com/v1/turn/keys/${this.env.TURN_KEY_ID}/credentials/${path}`, {
      method: "POST",
      headers: { Authorization: `Bearer ${this.env.TURN_KEY_API_TOKEN}`, "Content-Type": "application/json" },
      body: body && JSON.stringify(body),
      signal: AbortSignal.timeout(REQUEST_MS),
    });
  }

  /** `path` is below the account's Realtime settings: this service's key unless told otherwise. */
  private manageKey(method: "GET" | "PUT" | "DELETE", body?: object, path = `turn_keys/${this.env.TURN_KEY_ID}`): Promise<Response> {
    const { CF_ACCOUNT_ID: account, RELAY_API_TOKEN: token } = this.env;
    return fetch(`https://api.cloudflare.com/client/v4/accounts/${account}/realtime/${path}`, {
      method,
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      body: body && JSON.stringify(body),
      signal: AbortSignal.timeout(REQUEST_MS),
    });
  }
}

function dayOf(ms: number): string {
  return new Date(ms).toISOString().slice(0, 10);
}
function gigabytes(setting: string | undefined): number {
  const gb = Number(setting);
  return Number.isFinite(gb) && gb > 0 ? gb * GB : 0;
}

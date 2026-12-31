import type { Lobby } from "./lobby";
import type { Match } from "./match";
import type { Room } from "./room";

export interface Env {
  LOBBY: DurableObjectNamespace<Lobby>;
  ROOM: DurableObjectNamespace<Room>;
  MATCH: DurableObjectNamespace<Match>;

  RELAY_ENABLED: string;
  RELAY_MONTHLY_LIMIT_GB: string;
  RELAY_DAILY_LIMIT_GB: string;
  // Secrets, set with `wrangler secret put`. All five are needed for the relay.
  TURN_KEY_ID?: string;
  TURN_KEY_API_TOKEN?: string;
  CF_ACCOUNT_ID?: string;
  RELAY_API_TOKEN?: string;
  RELAY_HOST_CODE?: string;
}

export function randomId(bytes: number): string {
  const b = crypto.getRandomValues(new Uint8Array(bytes));
  return Array.from(b, (v) => v.toString(16).padStart(2, "0")).join("");
}

/** Parses a WebSocket message as a JSON object, or returns null. */
export function parseMessage(raw: string | ArrayBuffer, maxSize: number): Record<string, unknown> | null {
  if (typeof raw !== "string" || raw.length > maxSize) return null;
  try {
    const value: unknown = JSON.parse(raw);
    return typeof value === "object" && value !== null && !Array.isArray(value)
      ? (value as Record<string, unknown>)
      : null;
  } catch {
    return null;
  }
}

export function text(value: unknown, maxLength: number): string | null {
  return typeof value === "string" && value.length > 0 && value.length <= maxLength ? value : null;
}

import * as entrypoint from "./src/index.ts" with { type: "cf-worker" };

// Plain objects instead of the "cf/config" helpers: `cf` is installed globally,
// and a global package cannot be imported from here.
export default {
  worker: {
    name: "gsf-rooms",
    entrypoint,
    compatibilityDate: "2026-08-01",
    env: { ROOMS: { type: "durable-object", worker: "gsf-rooms", exportName: "Room" } },
    // SQLite storage is the only kind available on the Free plan.
    exports: { Room: { type: "durable-object", storage: "sqlite" } },
  },
};

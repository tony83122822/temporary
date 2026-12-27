import { bindings, defineConfig, exports } from "cf/config";
import * as entrypoint from "./src/index.ts" with { type: "cf-worker" };

export default defineConfig({
  worker: {
    name: "gsf-rooms",
    entrypoint,
    compatibilityDate: "2026-08-01",
    env: { ROOMS: bindings.durableObject({ worker: "gsf-rooms", exportName: "Room" }) },
    // SQLite storage is the only kind available on the Free plan.
    exports: { Room: exports.durableObject({ storage: "sqlite" }) },
  },
});

import { cloudflareTest } from "@cloudflare/vitest-plugin";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [
    cloudflareTest({
      wrangler: { configPath: "./wrangler.jsonc" },
      miniflare: {
        bindings: {
          RELAY_ENABLED: "true",
          TURN_KEY_ID: "test-key",
          TURN_KEY_API_TOKEN: "test-token",
          CF_ACCOUNT_ID: "test-account",
          RELAY_API_TOKEN: "test-api-token",
          RELAY_HOST_CODE: "test-host-code-0123",
        },
      },
    }),
  ],
});

// The real service, with Cloudflare's relay replaced by a local coturn server.
// Used by e2e.mjs only.
import service, { Lobby, Match, Room } from "../src/index";

export { Lobby, Match, Room };

globalThis.fetch = async (input, init) => {
  const url = String(input);
  if (url.endsWith("/graphql")) {
    return Response.json({ data: { viewer: { accounts: [{ callsTurnUsageAdaptiveGroups: [] }] } } });
  }
  if (url.endsWith("/generate-ice-servers")) {
    const relay = JSON.parse(String(init?.headers && (init.headers as Record<string, string>)["Authorization"]!.slice(7)));
    return Response.json({ iceServers: [{ urls: [relay.url], username: "test", credential: "secret" }] });
  }
  return new Response(null, { status: 204 });
};

export default service;

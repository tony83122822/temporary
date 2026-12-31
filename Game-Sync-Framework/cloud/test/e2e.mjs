// Runs the real programs together: the service in Cloudflare's local runtime,
// one host and four players over real WebRTC connections. One player loses the
// link part-way, and one sits on a separate network that can reach the service
// and the relay but not the host.
//
// Needs Linux, root (for the separate networks), iproute2, coturn, and the
// native build: cmake --build --preset clang
// Usage: node test/e2e.mjs [folder with gsf_host and gsf_join] [seconds]
import { execSync, spawn } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const cloud = dirname(dirname(fileURLToPath(import.meta.url)));
const programs = resolve(process.argv[2] ?? join(cloud, "..", "build", "clang"));
const seconds = Number(process.argv[3] ?? 30);
const port = 8799;
// Two networks, each with a link to this machine and no route between them.
const networks = [
  { space: "gsf-home", device: "gsf0", here: "10.77.1.1", there: "10.77.1.2" },
  { space: "gsf-away", device: "gsf1", here: "10.77.2.1", there: "10.77.2.2" },
];
const [home, away] = networks;
const running = [];

function run(name, command, args, options = {}) {
  const child = spawn(command, args, { stdio: ["ignore", "pipe", "pipe"], ...options });
  const p = { name, child, output: "", exited: new Promise((done) => child.on("exit", done)) };
  child.on("error", (e) => (p.output += `${e}\n`));
  for (const stream of [child.stdout, child.stderr]) stream.on("data", (d) => (p.output += d));
  running.push(p);
  return p;
}
async function waitFor(p, pattern, ms) {
  const until = Date.now() + ms;
  while (Date.now() < until) {
    const found = pattern.exec(p.output);
    if (found) return found;
    await new Promise((r) => setTimeout(r, 50));
  }
  throw new Error(`${p.name} never printed ${pattern}:\n${p.output.slice(-3000)}`);
}
function check(condition, what) {
  console.log(`${condition ? "ok  " : "FAIL"} ${what}`);
  if (!condition) process.exitCode = 1;
}
function removeNetworks() {
  for (const n of networks) {
    try {
      execSync(`ip netns del ${n.space}`, { stdio: "ignore" }); // takes its link with it
    } catch {}
  }
}
function addNetworks() {
  removeNetworks();
  if (execSync("cat /proc/sys/net/ipv4/ip_forward").toString().trim() !== "0") {
    throw new Error("IP forwarding is on, so the two test networks would not be separate");
  }
  for (const n of networks) {
    execSync(
      `ip netns add ${n.space} && ip link add ${n.device} type veth peer name eth0 netns ${n.space} &&
       ip addr add ${n.here}/24 dev ${n.device} && ip link set ${n.device} up &&
       ip -n ${n.space} addr add ${n.there}/24 dev eth0 && ip -n ${n.space} link set eth0 up && ip -n ${n.space} link set lo up`,
    );
  }
}
const inside = (n, name, program, args) =>
  run(name, "ip", ["netns", "exec", n.space, join(programs, program), "--service", `ws://${n.here}:${port}`, ...args]);
const hashes = (p) => new Map([...p.output.matchAll(/^hash (\d+) (\w+)$/gm)].map((m) => [m[1], m[2]]));

try {
  addNetworks();
  const relay = JSON.stringify({ url: `turn:${away.here}:3479?transport=udp` });
  run("relay", "turnserver", ["-n", "-a", "-u", "test:secret", "-r", "gsf", "-p", "3479", "-L", home.here, "-L", away.here, "-E", home.here,
    "--no-tls", "--no-dtls", "--no-cli", "--log-file", "stdout"]);
  const worker = run("service", join(cloud, "node_modules", ".bin", "wrangler"), [
    "dev", "test/e2e-worker.ts", "--ip", "0.0.0.0", "--port", String(port), "--persist-to", mkdtempSync(join(tmpdir(), "gsf-")),
    ...["RELAY_ENABLED:true", "TURN_KEY_ID:k", `TURN_KEY_API_TOKEN:${relay}`, "CF_ACCOUNT_ID:a", "RELAY_API_TOKEN:t", "RELAY_HOST_CODE:e2e-relay-code-01"].flatMap((v) => ["--var", v]),
  ], { cwd: cloud, detached: true, env: { ...process.env, CI: "1", WRANGLER_SEND_METRICS: "false" } });
  await waitFor(worker, /Ready on/, 30_000);

  const host = inside(home, "host", "gsf_host", ["--report", "--relay-code", "e2e-relay-code-01", "--seconds", String(seconds)]);
  const room = (await waitFor(host, /^room (\w+)$/m, 10_000))[1];
  const player = (n, name, ...extra) => inside(n, name, "gsf_join", ["--room", room, "--player", name, "--report", ...extra]);
  const steady = player(home, "steady", "--bot", "1");
  const second = player(home, "second", "--bot", "2");
  const broken = player(home, "broken", "--bot", "3", "--break-after", "10");
  const relayed = player(away, "relayed", "--bot", "4", "--direct-time", "3");
  await waitFor(host, /^players 5$/m, 20_000);
  const extra = player(home, "extra");
  const players = [steady, second, broken, relayed];
  await Promise.all([host, extra, ...players].map((p) => p.exited));

  check(/session is full/.test(extra.output), "a sixth player is refused");
  check(/connected directly/.test(steady.output), "a player connects directly");
  check(/connected through the relay/.test(relayed.output) && !/connected directly/.test(relayed.output),
    "a player who cannot connect directly uses the relay");
  check(/replays 1/.test(broken.output), "a player who lost the link is caught up without a full download");
  const truth = hashes(host);
  for (const p of players) {
    const mine = [...hashes(p)];
    check(mine.length >= 3 && mine.every(([tick, hash]) => truth.get(tick) === hash), `${p.name} matches the host at ${mine.length} checks`);
    check(/desyncs 0,/.test(p.output), `${p.name} had no desync`);
    check(/ended: the host ended the session/.test(p.output), `${p.name} was told when the host left`);
  }
  console.log(/^sent .*$/m.exec(host.output)?.[0]);
  if (process.exitCode) for (const p of running) console.log(`--- ${p.name}\n${p.output.slice(-1500)}`);
} finally {
  for (const p of running) {
    if (p.child.exitCode !== null) continue;
    try {
      p.name === "service" ? process.kill(-p.child.pid) : p.child.kill();
    } catch {}
  }
  removeNetworks();
}

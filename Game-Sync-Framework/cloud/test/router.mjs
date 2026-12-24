// Puts players behind separate simulated home routers and checks each way of
// reaching the host: hole punching, a router port opened over UPnP, and going
// through another player.
//
// Needs Linux, root (for the separate networks), iproute2, nftables,
// miniupnpd, coturn (as the STUN server), and the native build: cmake --build --preset clang
// Usage: node test/router.mjs [folder with gsf_host and gsf_join]
import { execSync, spawn } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { hostname, tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const cloud = dirname(dirname(fileURLToPath(import.meta.url)));
const programs = resolve(process.argv[2] ?? join(cloud, "..", "build", "clang"));
const folder = mkdtempSync(join(tmpdir(), "gsf-"));
const port = 8797;
// Not a reserved range, because miniupnpd refuses to serve those. It exists
// only inside this test.
const internet = "11.77.0";
const service = `ws://${internet}.1:${port}`;
// "strict" routers use a new port for each destination, which defeats hole
// punching when the other side's router also filters by port.
const homes = [
  { name: "host", public: `${internet}.2`, lan: "192.168.71", upnp: true },
  { name: "strict", public: `${internet}.3`, lan: "192.168.72", strict: true },
  { name: "friend", public: `${internet}.4`, lan: "192.168.73", upnp: true },
];
const [hostHome, strictHome, friendHome] = homes;
const running = [];
const sh = (command) => execSync(command, { stdio: ["ignore", "pipe", "pipe"] }).toString();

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
  throw new Error(`${p.name} never printed ${pattern}`);
}
const openPorts = (home) => (sh(`ip netns exec gsf-router-${home.name} nft list chain inet filter prerouting_miniupnpd`).match(/dnat/g) ?? []).length;
async function waitForPorts(home, count) {
  for (let i = 0; i < 100 && openPorts(home) < count; ++i) await new Promise((r) => setTimeout(r, 100));
  await new Promise((r) => setTimeout(r, 500)); // for the friend to tell the host
}
function check(condition, what) {
  console.log(`${condition ? "ok  " : "FAIL"} ${what}`);
  if (!condition) process.exitCode = 1;
}
function removeNetworks() {
  for (const command of [...homes.flatMap((h) => [`ip netns del gsf-pc-${h.name}`, `ip netns del gsf-router-${h.name}`]), "ip link del gsfnet"]) {
    try {
      sh(command);
    } catch {}
  }
  for (const h of homes) rmSync(`/etc/netns/gsf-pc-${h.name}`, { recursive: true, force: true });
}
function addNetworks() {
  removeNetworks();
  sh(`ip link add gsfnet type bridge && ip addr add ${internet}.1/24 dev gsfnet && ip link set gsfnet up`);
  for (const h of homes) {
    const router = `gsf-router-${h.name}`, pc = `gsf-pc-${h.name}`;
    sh(`ip netns add ${router} && ip netns add ${pc}
        ip link add gsf-${h.name} type veth peer name wan netns ${router} && ip link set gsf-${h.name} master gsfnet up
        ip -n ${router} link add lan type veth peer name eth0 netns ${pc}
        ip -n ${router} addr add ${h.public}/24 dev wan && ip -n ${router} addr add ${h.lan}.1/24 dev lan
        ip -n ${router} link set wan up && ip -n ${router} link set lan up && ip -n ${router} link set lo up
        ip -n ${pc} addr add ${h.lan}.2/24 dev eth0 && ip -n ${pc} link set eth0 up && ip -n ${pc} link set lo up
        ip -n ${pc} route add default via ${h.lan}.1
        ip netns exec ${router} sh -c 'echo 1 > /proc/sys/net/ipv4/ip_forward'`);
    // Like a home router: hide the network behind one address, and let in
    // only replies and what UPnP has opened.
    const rules = join(folder, `${router}.nft`);
    writeFileSync(rules, `
      table inet filter {
        chain input { type filter hook input priority 0; ct state established,related accept; iifname "wan" drop; }
        chain forward {
          type filter hook forward priority 0; policy drop;
          ct state established,related accept
          iifname "lan" accept
          jump miniupnpd
        }
        chain miniupnpd {}
        chain prerouting { type nat hook prerouting priority -100; jump prerouting_miniupnpd; }
        chain postrouting { type nat hook postrouting priority 100; jump postrouting_miniupnpd; oifname "wan" masquerade ${h.strict ? "fully-random" : ""}; }
        chain prerouting_miniupnpd {}
        chain postrouting_miniupnpd {}
      }`);
    sh(`ip netns exec ${router} nft -f ${rules}`);
    if (h.upnp) startUpnp(h);
    // Inside these networks, Cloudflare's STUN server is the one started below.
    mkdirSync(`/etc/netns/${pc}`, { recursive: true });
    writeFileSync(`/etc/netns/${pc}/hosts`, `127.0.0.1 localhost ${hostname()}\n${internet}.1 stun.cloudflare.com\n`);
  }
}

function startUpnp(h) {
  const settings = join(folder, `${h.name}.conf`);
  writeFileSync(settings, `ext_ifname=wan
listening_ip=lan
port=0
enable_upnp=yes
enable_pcp_pmp=no
secure_mode=yes
uuid=00000000-0000-0000-0000-000000000001
allow 1024-65535 ${h.lan}.0/24 1024-65535
deny 0-65535 0.0.0.0/0 0-65535
`);
  run(`router ${h.name}`, "ip", ["netns", "exec", `gsf-router-${h.name}`, "miniupnpd", "-d", "-f", settings, "-P", join(folder, `${h.name}.pid`)]);
}

try {
  addNetworks();
  run("stun", "turnserver", ["-n", "-S", "-p", "3478", "-L", `${internet}.1`, "--no-tls", "--no-dtls", "--no-cli", "--log-file", "stdout"]);
  const worker = run("service", join(cloud, "node_modules", ".bin", "wrangler"),
    ["dev", "--ip", "0.0.0.0", "--port", String(port), "--persist-to", folder],
    { cwd: cloud, detached: true, env: { ...process.env, CI: "1", WRANGLER_SEND_METRICS: "false" } });
  await waitFor(worker, /Ready on/, 30_000);

  const start = (name, home, program, ...args) =>
    run(name, "ip", ["netns", "exec", `gsf-pc-${home.name}`, join(programs, program), "--service", service, "--report", ...args]);
  const roomOf = async (host) => (await waitFor(host, /^room (\w+)$/m, 10_000))[1];

  // One host whose router opens a port, one whose router does not, and one
  // more of those with a friend who can pass packets on.
  const open = start("open host", hostHome, "gsf_host", "--seconds", "32");
  const shut = start("shut host", hostHome, "gsf_host", "--seconds", "32", "--no-upnp");
  const helped = start("helped host", hostHome, "gsf_host", "--seconds", "32", "--no-upnp");
  const [, address] = await waitFor(open, /^router port open at ([\d.]+):\d+$/m, 10_000);
  check(address === hostHome.public && openPorts(hostHome) === 1, "the host's router opens a port");

  const friend = start("friend", friendHome, "gsf_join", "--relay", "--player", "friend", "--bot", "1", "--room", await roomOf(helped));
  await waitFor(friend, /connected directly/, 10_000);
  check(true, "two players behind ordinary routers connect directly by hole punching");
  await waitForPorts(friendHome, 6);

  const quick = ["--direct-time", "4", "--bot", "2"];
  const viaPort = start("player with open host", strictHome, "gsf_join", ...quick, "--room", await roomOf(open));
  const none = start("player with shut host", strictHome, "gsf_join", ...quick, "--seconds", "22", "--room", await roomOf(shut));
  const viaFriend = start("player with helped host", strictHome, "gsf_join", ...quick, "--room", await roomOf(helped));
  await Promise.all([open, shut, helped, friend, viaPort, none, viaFriend].map((p) => p.exited));

  const hashes = (p) => new Map([...p.output.matchAll(/^hash (\d+) (\w+)$/gm)].map((m) => [m[1], m[2]]));
  const matches = (player, host) => {
    const truth = hashes(host), mine = [...hashes(player)];
    return mine.length >= 2 && mine.every(([tick, hash]) => truth.get(tick) === hash) && /desyncs 0,/.test(player.output);
  };
  check(!/connected/.test(none.output), "a player behind a strict router cannot reach a host without help");
  check(/connected directly/.test(viaPort.output) && matches(viaPort, open), "the same player gets in through the open router port");
  check(/connected through another player/.test(viaFriend.output) && matches(viaFriend, helped), "the same player gets in through the friend, in sync with the host");
  check(matches(friend, helped), "the friend stays in sync too");
  check(openPorts(hostHome) === 0 && openPorts(friendHome) === 0, "all router ports are closed at the end");
} catch (e) {
  console.log(`FAIL ${e.message}`);
  process.exitCode = 1;
} finally {
  if (process.exitCode) for (const p of running) console.log(`--- ${p.name}\n${p.output.slice(-1500)}`);
  for (const p of running) {
    if (p.child.exitCode !== null) continue;
    try {
      p.name === "service" ? process.kill(-p.child.pid) : p.child.kill();
    } catch {}
  }
  removeNetworks();
}

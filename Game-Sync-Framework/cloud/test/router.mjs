// Puts a host and a player behind two separate home routers and checks that
// the host's router port (opened over UPnP) is what lets the player in.
//
// Needs Linux, root (for the separate networks), iproute2, nftables,
// miniupnpd, and the native build: cmake --build --preset clang
// Usage: node test/router.mjs [folder with gsf_host and gsf_join]
import { execSync, spawn } from "node:child_process";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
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
const homes = [
  { name: "a", public: `${internet}.2`, lan: "192.168.71" },
  { name: "b", public: `${internet}.3`, lan: "192.168.72" },
];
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
        chain forward {
          type filter hook forward priority 0; policy drop;
          ct state established,related accept
          iifname "lan" accept
          jump miniupnpd
        }
        chain miniupnpd {}
        chain prerouting { type nat hook prerouting priority -100; jump prerouting_miniupnpd; }
        chain postrouting { type nat hook postrouting priority 100; jump postrouting_miniupnpd; oifname "wan" masquerade; }
        chain prerouting_miniupnpd {}
        chain postrouting_miniupnpd {}
      }`);
    sh(`ip netns exec ${router} nft -f ${rules}`);
  }
}

try {
  addNetworks();
  const settings = join(folder, "miniupnpd.conf");
  writeFileSync(settings, `ext_ifname=wan
listening_ip=lan
port=0
enable_upnp=yes
enable_pcp_pmp=no
secure_mode=yes
uuid=00000000-0000-0000-0000-000000000001
allow 1024-65535 ${homes[0].lan}.0/24 1024-65535
deny 0-65535 0.0.0.0/0 0-65535
`);
  run("router", "ip", ["netns", "exec", "gsf-router-a", "miniupnpd", "-d", "-f", settings, "-P", join(folder, "pid")]);
  const worker = run("service", join(cloud, "node_modules", ".bin", "wrangler"),
    ["dev", "--ip", "0.0.0.0", "--port", String(port), "--persist-to", folder],
    { cwd: cloud, detached: true, env: { ...process.env, CI: "1", WRANGLER_SEND_METRICS: "false" } });
  await waitFor(worker, /Ready on/, 30_000);

  const start = (name, home, program, ...args) =>
    run(name, "ip", ["netns", "exec", `gsf-pc-${home.name}`, join(programs, program), "--service", service, ...args]);
  const open = start("host", homes[0], "gsf_host", "--seconds", "20");
  const shut = start("host without UPnP", homes[0], "gsf_host", "--seconds", "20", "--no-upnp");
  const [, address] = await waitFor(open, /^router port open at ([\d.]+):\d+$/m, 10_000);
  check(address === homes[0].public, "the host's router opens a port");
  const mappings = () => sh("ip netns exec gsf-router-a nft list chain inet filter prerouting_miniupnpd");
  check(/dnat/.test(mappings()), "the router lists the port");

  const join1 = start("player", homes[1], "gsf_join", "--seconds", "12", "--room", (await waitFor(open, /^room (\w+)$/m, 10_000))[1]);
  const join2 = start("player without UPnP", homes[1], "gsf_join", "--seconds", "12", "--room", (await waitFor(shut, /^room (\w+)$/m, 10_000))[1]);
  await Promise.all([join1, join2, open, shut].map((p) => p.exited));
  check(/connected directly/.test(join1.output) && /snapshots 1/.test(join1.output), "a player behind another router connects through it");
  check(!/connected/.test(join2.output), "without the port the same player cannot connect directly");
  check(!/dnat/.test(mappings()), "the port is closed when the host leaves");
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

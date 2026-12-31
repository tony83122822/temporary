// Plays both games in a real browser: joins a native host over WebRTC, breaks
// the link once, and plays a cloud match to the end between two pages.
//
// Needs the native build (cmake --build --preset clang) and Playwright with
// Chromium: npm install --no-save playwright && npx playwright install chromium
// Usage: node test/browser.mjs [folder with gsf_host] [folder for screenshots]
import { spawn } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";

const cloud = dirname(dirname(fileURLToPath(import.meta.url)));
const programs = resolve(process.argv[2] ?? join(cloud, "..", "build", "clang"));
const shots = process.argv[3];
const port = 8798;
const site = `http://localhost:${port}`;
const running = [];

function run(name, command, args, options = {}) {
  const child = spawn(command, args, { stdio: ["ignore", "pipe", "pipe"], detached: true, ...options });
  const p = { name, child, output: "", exited: new Promise((done) => child.on("exit", done)) };
  child.on("error", (e) => (p.output += `${e}\n`));
  for (const stream of [child.stdout, child.stderr]) stream.on("data", (d) => (p.output += d));
  running.push(p);
  return p;
}
async function until(what, test, ms = 20_000) {
  const end = Date.now() + ms;
  while (Date.now() < end) {
    const value = await test();
    if (value) return value;
    await new Promise((r) => setTimeout(r, 50));
  }
  throw new Error(`timed out: ${what}`);
}
function check(condition, what) {
  console.log(`${condition ? "ok  " : "FAIL"} ${what}`);
  if (!condition) process.exitCode = 1;
}
const problems = [];
async function openPage(browser, name) {
  const page = await (await browser.newContext()).newPage();
  page.on("pageerror", (e) => problems.push(`${name}: ${e.message}`));
  await page.goto(site);
  await page.fill("#name", name);
  return page;
}

async function factory(browser) {
  const host = run("host", join(programs, "gsf_host"), ["--service", `ws://localhost:${port}`, "--room", "Test room", "--report", "--seconds", "25"]);
  await until("the room opens", () => /^room /m.test(host.output));
  const page = await openPage(browser, "Browser");
  await page.click("#refresh");
  await page.getByRole("listitem").filter({ hasText: "Test room" }).getByRole("button").click();
  await until("playing", () => page.evaluate(() => window.game?.core.state === 2 && document.getElementById("notice").hidden));
  check((await page.evaluate(() => window.game.connection.status)) === "direct", "the browser joins from the room list with a direct link");

  // Build a line with the mouse: a miner, belts by dragging, and a chest.
  const box = await page.locator("#map").boundingBox();
  const at = (x, y) => [box.x + box.width / 2 + (x + 0.5) * 28, box.y + box.height / 2 + (y + 0.5) * 28];
  await page.click("[data-tool='1']");
  await page.mouse.click(...at(-4, 0));
  await page.click("[data-tool='2']");
  await page.mouse.move(...at(-3, 0));
  await page.mouse.down();
  await page.mouse.move(...at(1, 0), { steps: 3 });
  await page.mouse.up();
  await page.click("[data-tool='4']");
  await page.mouse.click(...at(2, 0));
  const delivered = () => page.evaluate(() => window.game.core.stock(66, 64).ore);
  check((await until("ore arrives", delivered)) > 0, "buildings placed with the mouse work and belts carry ore");
  if (shots) await page.screenshot({ path: join(shots, "factory.png") });

  await page.evaluate(() => window.game.connection.breakLink());
  await until("reconnected", () => page.evaluate(() => window.game.connection.status === "direct" && window.game.core.replays === 1));
  check(true, "after a broken link the browser is caught up without a full download");

  // Compare the world at the ticks the host prints.
  await page.evaluate(() => {
    const seen = (window.seen = {});
    const { core } = window.game;
    const update = core.update;
    core.update = () => {
      update();
      if (core.tick % 100 === 0) seen[core.tick] = core.worldHash;
    };
  });
  await host.exited;
  const truth = new Map([...host.output.matchAll(/^hash (\d+) (\w+)$/gm)].map((m) => [m[1], m[2]]));
  const seen = Object.entries(await page.evaluate(() => window.seen));
  check(seen.length >= 2 && seen.every(([tick, hash]) => !truth.has(tick) || truth.get(tick) === hash) && seen.some(([tick]) => truth.has(tick)),
    `the browser's world matches the host at ${seen.filter(([t]) => truth.has(t)).length} checks`);
  check((await page.evaluate(() => window.game.core.desyncs)) === 0, "the browser had no desync");
  check(await until("told of the end", () => page.getByText("The host ended the session").isVisible()), "the browser is told when the host leaves");
}

async function cards(browser) {
  const ann = await openPage(browser, "Ann");
  await ann.click("#create");
  await ann.waitForURL(/match=/);
  const ben = await openPage(browser, "Ben");
  await ben.goto(ann.url());
  await Promise.all([ann, ben].map((p) => p.waitForSelector("#table:not([hidden])")));
  check(true, "a second player joins with the link and the match starts");
  if (shots) await ann.screenshot({ path: join(shots, "cards.png"), fullPage: true });

  const headline = (p) => p.textContent("#headline");
  let turns = 0, reloaded = false;
  while (!/won/.test(await headline(ann)) && turns < 200) {
    const page = await until("someone's turn", async () => {
      for (const p of [ann, ben]) if ((await headline(p)) === "Your turn") return p;
      return /won/.test(await headline(ann)) ? ann : null;
    });
    if (/won/.test(await headline(page))) break;
    if (++turns === 4 && !reloaded) {
      reloaded = true;
      const hand = await page.locator("#hand button").allTextContents();
      await page.reload();
      await page.waitForSelector("#table:not([hidden])");
      check(JSON.stringify(await page.locator("#hand button").allTextContents()) === JSON.stringify(hand), "a reloaded page gets its seat and hand back");
    }
    const playable = page.locator("#hand button:enabled");
    if ((await playable.count()) === 0) await page.click("#draw");
    else {
      await playable.first().click();
      if (await page.locator("#suits").isVisible()) await page.locator("#suits button").first().click();
    }
    await until("the move is accepted", async () => (await headline(page)) !== "Your turn");
  }
  const results = await Promise.all([ann, ben].map(headline));
  check(results.includes("You won") && results.some((r) => /^(Ann|Ben) won$/.test(r)), `the match ends for both players after ${turns} turns`);
}

try {
  const worker = run("service", join(cloud, "node_modules", ".bin", "wrangler"),
    ["dev", "--port", String(port), "--persist-to", mkdtempSync(join(tmpdir(), "gsf-"))],
    { cwd: cloud, env: { ...process.env, CI: "1", WRANGLER_SEND_METRICS: "false" } });
  await until("the service starts", () => /Ready on/.test(worker.output), 30_000);
  const browser = await chromium.launch();
  try {
    await Promise.all([factory(browser), cards(browser)]);
  } finally {
    await browser.close();
  }
  check(problems.length === 0, `no page errors ${problems.join("; ")}`);
} catch (e) {
  for (const p of running) console.log(`--- ${p.name}\n${p.output.slice(-1500)}`);
  throw e;
} finally {
  for (const p of running) {
    if (p.child.exitCode !== null) continue;
    try {
      process.kill(-p.child.pid);
    } catch {}
  }
}

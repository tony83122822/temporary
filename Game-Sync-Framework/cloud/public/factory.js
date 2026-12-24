// The factory game in a browser: draws the world and sends the player's actions.
import { loadCore, State } from "./core.js";
import { DirectConnection } from "./direct.js";
import { playerName, socketUrl } from "./player.js";

const $ = (id) => document.getElementById(id);
const Kind = { Empty: 0, Miner: 1, Belt: 2, Assembler: 3, Chest: 4 };
const KIND_NAMES = ["Empty ground", "Miner", "Belt", "Assembler", "Chest"];
const KIND_COLORS = ["", "#8a6a45", "#3c464f", "#42658a", "#7b5a8c"];
const ITEM_COLORS = ["#d98b4a", "#d5dde3"]; // ore, gear
const PLAYER_COLORS = ["#f2a33a", "#5ec2a8", "#e57a9a", "#8fb4ff", "#c9d65b"];
const DIRECTIONS = [[1, 0], [0, 1], [-1, 0], [0, -1]]; // as factory::Dir
const ARROWS = ["→", "↓", "←", "↑"];
const TILE_BYTES = 12;

const room = new URLSearchParams(location.search).get("room") ?? "";
const directTime = Number(new URLSearchParams(location.search).get("directTime") ?? 12) * 1000;

let connection;
const core = await loadCore(playerName(), (channel, message) => connection?.send(channel, message));
connection = new DirectConnection(
  socketUrl(`/rooms/${encodeURIComponent(room)}`),
  {
    connected: () => core.connected(),
    disconnected: () => core.disconnected(),
    receive(channel, bytes) {
      core.receive(channel, bytes);
      endIfOver();
    },
  },
  directTime,
);
window.game = { core, connection }; // for the end-to-end test and the console

function endIfOver() {
  if (core.state === State.Closed) connection.end(`The host ended the session: ${core.closeReason}`);
  if (core.state === State.Refused) connection.end(`You could not join: ${core.refusal}`);
}

// --- Simulation -------------------------------------------------------------

let tiles = new Uint8Array(core.size * core.size * TILE_BYTES);
let next = performance.now();
function runTicks() {
  const now = performance.now();
  // A page in the background gets few timer calls; the core catches up by itself.
  if (now - next > 1000) next = now;
  while (next <= now) {
    connection.update();
    core.update();
    endIfOver();
    next += 1000 / core.ticksPerSecond;
  }
}
setInterval(runTicks, 20);

// --- Status -----------------------------------------------------------------

const LINK_TEXT = { connecting: "Connecting…", direct: "Direct link", throughPlayer: "Through another player", relayed: "Through the relay", ended: "Ended" };
function showStatus() {
  $("link").textContent = LINK_TEXT[connection.status];
  const waiting = connection.status === "connecting" || connection.status === "ended" || core.state !== State.Playing;
  $("notice").hidden = !waiting;
  if (waiting) {
    $("notice").textContent =
      connection.status === "ended" ? connection.endReason : connection.status === "connecting" ? "Connecting to the host…" : "Loading the world…";
  }
  $("players").textContent = core.players
    .filter((p) => p.online)
    .map((p) => (p.id === core.playerId ? `${p.name} (you)` : p.name))
    .join(", ");
  const { x, y } = pointer;
  if (inside(x, y)) {
    const at = tileAt(x, y);
    const { ore, gears } = core.stock(x, y);
    $("info").textContent = `${KIND_NAMES[tiles[at]]} at ${x}, ${y}` + (ore + gears > 0 ? `. Holds ${ore} ore and ${gears} gears` : "");
  }
}
setInterval(showStatus, 200);

// --- Map --------------------------------------------------------------------

const canvas = $("map");
const draw = canvas.getContext("2d");
const camera = { x: core.size / 2, y: core.size / 2, zoom: 28 }; // centre in tiles, pixels per tile
const pointer = { x: -1, y: -1, tileX: camera.x, tileY: camera.y };

const inside = (x, y) => x >= 0 && y >= 0 && x < core.size && y < core.size;
const tileAt = (x, y) => (y * core.size + x) * TILE_BYTES;

function render() {
  requestAnimationFrame(render);
  const scale = devicePixelRatio;
  const width = canvas.clientWidth, height = canvas.clientHeight;
  if (canvas.width !== Math.round(width * scale) || canvas.height !== Math.round(height * scale)) {
    canvas.width = Math.round(width * scale);
    canvas.height = Math.round(height * scale);
  }
  tiles = core.tiles().slice();
  const z = camera.zoom;
  draw.setTransform(scale, 0, 0, scale, 0, 0);
  draw.fillStyle = "#0e1114";
  draw.fillRect(0, 0, width, height);
  draw.translate(width / 2 - camera.x * z, height / 2 - camera.y * z);
  draw.fillStyle = "#20272d";
  draw.fillRect(0, 0, core.size * z, core.size * z);

  const left = Math.max(0, Math.floor(camera.x - width / 2 / z)), right = Math.min(core.size, Math.ceil(camera.x + width / 2 / z));
  const top = Math.max(0, Math.floor(camera.y - height / 2 / z)), bottom = Math.min(core.size, Math.ceil(camera.y + height / 2 / z));
  if (z >= 14) {
    draw.strokeStyle = "#2a323a";
    draw.lineWidth = 1;
    draw.beginPath();
    for (let x = left; x <= right; ++x) draw.moveTo(x * z, top * z), draw.lineTo(x * z, bottom * z);
    for (let y = top; y <= bottom; ++y) draw.moveTo(left * z, y * z), draw.lineTo(right * z, y * z);
    draw.stroke();
  }
  for (let y = top; y < bottom; ++y) for (let x = left; x < right; ++x) drawBuilding(x, y, z);
  // Items go on top, so that one crossing between two belts is not cut off.
  for (let y = top; y < bottom; ++y) for (let x = left; x < right; ++x) drawItems(x, y, z);

  if (inside(pointer.x, pointer.y) && tool !== "move") {
    draw.strokeStyle = "#f2a33a";
    draw.lineWidth = 2;
    draw.strokeRect(pointer.x * z, pointer.y * z, z, z);
    if (tool !== "remove" && tool !== String(Kind.Chest)) drawArrow(pointer.x, pointer.y, facing, z, "#f2a33a");
  }
  draw.font = "13px system-ui, sans-serif";
  for (const p of core.players) {
    if (!p.online || p.id === core.playerId) continue;
    const at = core.position(p.id, 1);
    draw.fillStyle = PLAYER_COLORS[(p.id - 1) % PLAYER_COLORS.length];
    draw.beginPath();
    draw.arc(at.x * z, at.y * z, 6, 0, Math.PI * 2);
    draw.fill();
    draw.fillText(p.name, at.x * z + 10, at.y * z + 4);
  }
}

function drawBuilding(x, y, z) {
  const at = tileAt(x, y), kind = tiles[at];
  if (kind === Kind.Empty) return;
  const gap = kind === Kind.Belt ? 0 : z * 0.06;
  draw.fillStyle = KIND_COLORS[kind];
  draw.fillRect(x * z + gap, y * z + gap, z - gap * 2, z - gap * 2);
  if (kind !== Kind.Chest) drawArrow(x, y, tiles[at + 1], z, "#ffffff59");
  if (kind === Kind.Miner || kind === Kind.Assembler) {
    draw.fillStyle = "#7ed08a";
    draw.fillRect(x * z + gap, (y + 0.86) * z, (z - gap * 2) * (tiles[at + 2] / 255), z * 0.08);
  }
}

function drawArrow(x, y, dir, z, color) {
  const [dx, dy] = DIRECTIONS[dir];
  const cx = (x + 0.5) * z, cy = (y + 0.5) * z, r = z * 0.2;
  draw.strokeStyle = color;
  draw.lineWidth = Math.max(1, z * 0.07);
  draw.beginPath();
  draw.moveTo(cx - dy * r - dx * r * 0.5, cy + dx * r - dy * r * 0.5);
  draw.lineTo(cx + dx * r * 0.8, cy + dy * r * 0.8);
  draw.lineTo(cx + dy * r - dx * r * 0.5, cy - dx * r - dy * r * 0.5);
  draw.stroke();
}

function drawItems(x, y, z) {
  const at = tileAt(x, y);
  if (tiles[at] !== Kind.Belt) return;
  const [dx, dy] = DIRECTIONS[tiles[at + 1]];
  for (let i = 0; i < tiles[at + 3]; ++i) {
    const along = tiles[at + 4 + i * 2] / 256 - 0.5;
    draw.fillStyle = ITEM_COLORS[tiles[at + 5 + i * 2]];
    draw.beginPath();
    draw.arc((x + 0.5 + dx * along) * z, (y + 0.5 + dy * along) * z, z * 0.13, 0, Math.PI * 2);
    draw.fill();
  }
}

// --- Input ------------------------------------------------------------------

let tool = "move";
let facing = 0;
let drag = null; // { button, x, y } in tiles while building, or in pixels while moving the map

function choose(name) {
  tool = name;
  for (const b of $("tools").querySelectorAll("[data-tool]")) b.setAttribute("aria-pressed", String(b.dataset.tool === name));
}
function turn(to) {
  facing = to;
  $("turn").textContent = `Facing ${ARROWS[facing]}`;
}
$("tools").onclick = (e) => {
  const name = e.target.dataset?.tool;
  if (name) choose(name);
};
$("turn").onclick = () => turn((facing + 1) % 4);
choose("move");

function track(e) {
  const box = canvas.getBoundingClientRect();
  pointer.tileX = camera.x + (e.clientX - box.left - box.width / 2) / camera.zoom;
  pointer.tileY = camera.y + (e.clientY - box.top - box.height / 2) / camera.zoom;
  pointer.x = Math.floor(pointer.tileX);
  pointer.y = Math.floor(pointer.tileY);
  core.setPosition(pointer.tileX, pointer.tileY);
}
function use(x, y) {
  if (!inside(x, y) || connection.status === "ended") return;
  if (tool === "remove") {
    if (tiles[tileAt(x, y)] !== Kind.Empty) core.remove(x, y);
  } else if (tiles[tileAt(x, y)] === Kind.Empty) {
    core.build(x, y, Number(tool), facing);
  }
}

canvas.onpointerdown = (e) => {
  canvas.setPointerCapture(e.pointerId);
  track(e);
  const moving = tool === "move" || e.button !== 0;
  drag = moving ? { moving, x: e.clientX, y: e.clientY } : { moving, x: pointer.x, y: pointer.y };
  // A belt waits for the drag to show which way it runs.
  if (!moving && tool !== String(Kind.Belt)) use(pointer.x, pointer.y);
};
canvas.onpointermove = (e) => {
  if (drag?.moving) {
    camera.x = clamp(camera.x - (e.clientX - drag.x) / camera.zoom);
    camera.y = clamp(camera.y - (e.clientY - drag.y) / camera.zoom);
    drag.x = e.clientX;
    drag.y = e.clientY;
  }
  track(e);
  if (!drag || drag.moving) return;
  // Visit every tile on the way, one step at a time.
  while (drag.x !== pointer.x || drag.y !== pointer.y) {
    const dx = pointer.x - drag.x, dy = pointer.y - drag.y;
    const step = Math.abs(dx) >= Math.abs(dy) ? [Math.sign(dx), 0] : [0, Math.sign(dy)];
    if (tool === String(Kind.Belt)) {
      turn(DIRECTIONS.findIndex(([x, y]) => x === step[0] && y === step[1]));
      use(drag.x, drag.y);
    }
    drag.x += step[0];
    drag.y += step[1];
    if (tool !== String(Kind.Belt)) use(drag.x, drag.y);
  }
};
canvas.onpointerup = () => {
  if (drag && !drag.moving && tool === String(Kind.Belt)) use(drag.x, drag.y);
  drag = null;
};
canvas.onpointercancel = () => (drag = null);
canvas.oncontextmenu = (e) => e.preventDefault();
canvas.onwheel = (e) => {
  e.preventDefault();
  camera.zoom = Math.min(64, Math.max(6, camera.zoom * Math.exp(-e.deltaY / 500)));
};
const clamp = (v) => Math.min(core.size, Math.max(0, v));

addEventListener("keydown", (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  const pan = { ArrowRight: 0, d: 0, ArrowDown: 1, s: 1, ArrowLeft: 2, a: 2, ArrowUp: 3, w: 3 }[e.key];
  if (pan !== undefined) {
    camera.x = clamp(camera.x + DIRECTIONS[pan][0] * 2);
    camera.y = clamp(camera.y + DIRECTIONS[pan][1] * 2);
  } else if (e.key === "r") turn((facing + 1) % 4);
  else if (e.key === "x") choose("remove");
  else if (e.key === "Escape") choose("move");
  else if (e.key >= "1" && e.key <= "4") choose(e.key);
  else return;
  e.preventDefault();
});

requestAnimationFrame(render);

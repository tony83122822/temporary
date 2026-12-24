// Wraps the C++ game core, compiled to WebAssembly.
import wasm from "../build/game.wasm";

interface Exports {
  memory: WebAssembly.Memory;
  _initialize(): void;
  gsf_buffer(size: number): number;
  gsf_output(): number;
  gsf_min_players(): number;
  gsf_max_players(): number;
  gsf_start(players: number, size: number): number;
  gsf_load(size: number): number;
  gsf_act(seat: number, size: number): number;
  gsf_finished(): number;
  gsf_state(): number;
  gsf_view(seat: number): number;
}

// The C++ standard library links a few console functions that a game never
// calls. Calling one is a bug in the game, so it stops the match.
const system = Object.fromEntries(
  WebAssembly.Module.imports(wasm).map(({ name }) => [
    name,
    () => {
      throw new Error(`the game called ${name}, which is not available here`);
    },
  ]),
);

export class Game {
  private readonly core: Exports;

  constructor() {
    this.core = new WebAssembly.Instance(wasm, { wasi_snapshot_preview1: system }).exports as unknown as Exports;
    this.core._initialize();
  }

  get minPlayers(): number {
    return this.core.gsf_min_players();
  }
  get maxPlayers(): number {
    return this.core.gsf_max_players();
  }
  get finished(): boolean {
    return this.core.gsf_finished() !== 0;
  }

  start(players: number): boolean {
    const seed = crypto.getRandomValues(new Uint8Array(16));
    return this.core.gsf_start(players, this.put(seed)) !== 0;
  }
  act(seat: number, action: string): boolean {
    return this.core.gsf_act(seat, this.put(new TextEncoder().encode(action))) !== 0;
  }
  load(state: Uint8Array): boolean {
    return this.core.gsf_load(this.put(state)) !== 0;
  }
  save(): Uint8Array<ArrayBuffer> {
    return this.take(this.core.gsf_state());
  }
  view(seat: number): string {
    return new TextDecoder().decode(this.take(this.core.gsf_view(seat)));
  }

  private put(data: Uint8Array): number {
    const at = this.core.gsf_buffer(data.length);
    new Uint8Array(this.core.memory.buffer, at, data.length).set(data);
    return data.length;
  }
  private take(size: number): Uint8Array<ArrayBuffer> {
    return new Uint8Array(this.core.memory.buffer, this.core.gsf_output(), size).slice() as Uint8Array<ArrayBuffer>;
  }
}

/** FNV-1a folded to 32 bits, the same function as gsf::hashBytes. */
export function hashText(value: string): number {
  let h = 14695981039346656037n;
  for (const b of new TextEncoder().encode(value)) h = BigInt.asUintN(64, (h ^ BigInt(b)) * 1099511628211n);
  return Number((h ^ (h >> 32n)) & 0xffffffffn);
}

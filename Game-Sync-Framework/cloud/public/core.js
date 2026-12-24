// Wraps the C++ sync client and factory game, compiled to WebAssembly.

export const State = { Offline: 0, Joining: 1, Playing: 2, Refused: 3, Closed: 4 };

const REFUSALS = {
  1: "the host runs a different version",
  2: "the host runs a different game",
  3: "the session is full",
  5: "too many actions were sent",
  6: "you joined from somewhere else",
};

/** @param {(channel: number, message: Uint8Array) => void} send */
export async function loadCore(playerName, send) {
  const module = await WebAssembly.compileStreaming(fetch("factory.wasm"));
  // Console functions that the C++ library links but the game never calls.
  const system = Object.fromEntries(
    WebAssembly.Module.imports(module).map(({ name }) => [
      name,
      () => {
        throw new Error(`the game called ${name}, which is not available here`);
      },
    ]),
  );
  const view = (at, size) => new Uint8Array(core.memory.buffer, at, size);
  const instance = await WebAssembly.instantiate(module, {
    wasi_snapshot_preview1: system,
    gsf: { send: (channel, at, size) => send(channel, view(at, size).slice()) },
  });
  const core = /** @type {any} */ (instance.exports);
  core._initialize();

  const put = (bytes) => view(core.gsf_buffer(bytes.length), bytes.length).set(bytes);
  const take = (size) => view(core.gsf_output(), size);
  put(new TextEncoder().encode(playerName));
  core.gsf_create();

  return {
    connected: () => core.gsf_connected(),
    disconnected: () => core.gsf_disconnected(),
    receive(channel, bytes) {
      put(bytes);
      core.gsf_receive(channel);
    },
    update: () => core.gsf_update(),
    get state() { return core.gsf_state(); },
    get refusal() { return REFUSALS[core.gsf_refusal()] ?? "the connection sent something unexpected"; },
    get closeReason() { return new TextDecoder().decode(take(core.gsf_close_reason())); },
    get tick() { return core.gsf_tick(); },
    get ticksPerSecond() { return core.gsf_ticks_per_second(); },
    get playerId() { return core.gsf_player_id(); },
    get desyncs() { return core.gsf_desyncs(); },
    get replays() { return core.gsf_replays(); },
    get worldHash() { return (core.gsf_world_hash() >>> 0).toString(16).padStart(8, "0"); },
    get players() {
      return Array.from({ length: core.gsf_player_count() }, (_, i) => ({
        id: core.gsf_player(i),
        online: core.gsf_player_online(i) !== 0,
        name: new TextDecoder().decode(take(core.gsf_player_name(i))),
      }));
    },
    /** In tiles. blend is 0 to 1 between the last two known positions. */
    position: (player, blend) => ({
      x: core.gsf_player_x(player, Math.round(blend * 256)) / 256,
      y: core.gsf_player_y(player, Math.round(blend * 256)) / 256,
    }),
    setPosition: (x, y) => core.gsf_set_position(Math.round(x * 256), Math.round(y * 256)),

    size: core.factory_size(),
    build: (x, y, kind, dir) => core.factory_build(x, y, kind, dir),
    remove: (x, y) => core.factory_remove(x, y),
    stock: (x, y) => ({ ore: core.factory_stock(x, y, 0), gears: core.factory_stock(x, y, 1) }),
    /** Valid until the next call. The layout is described in factory_client.cpp. */
    tiles: () => take(core.factory_tiles()),
  };
}

# Game sync framework

A C++20 framework that keeps a game world in sync between about five players, built with Clang for Windows x86-64 and Linux amd64 (including WSL2). It has two modes:

- **Player-hosted, real time.** One player's computer runs the game, and the others connect to it directly. For games like Factorio or Mindustry. The session ends when the host leaves.
- **Cloud-hosted, turn based.** A free Cloudflare Worker runs the match. For board and card games with a few actions per second at most.

Study documents, open in a browser: [how it works](docs/how-it-works.html), [repair and traffic](docs/sync-repair-and-traffic.html), [local test setup](docs/local-test-setup.html).

Both modes accept browser players. Two sample games are included: a small factory with miners, belts and assemblers, and the card game Crazy Eights.

## Status

| Part of the design | State |
| --- | --- |
| Sync, catch-up after a break, desync check and repair | Done |
| Direct links by hole punching | Done |
| Router port, by UPnP or by hand | Done for the host |
| Relay through another player | Done; the relaying player uses `gsf_join --relay` and needs UPnP |
| Relay through Cloudflare, with a monthly limit | Done; off until you set it up |
| Lobby and cloud-hosted matches | Done |
| Browser players for both modes | Done |

Not tested yet:

- a real Cloudflare deployment. The Worker was tested in Cloudflare's local runtime, and the relay with a local TURN server and a fake usage service;
- real home routers. The tests simulate them on one Linux computer;
- real Windows. The Windows programs were cross-built on Linux and run under Wine. Building on Windows itself is untested;
- browsers other than Chromium.

## Build

On Linux or WSL2 (Ubuntu 24.04):

```sh
sudo apt install clang lld cmake ninja-build git libclang-rt-18-dev
cmake --preset clang && cmake --build --preset clang && ctest --preset clang
```

The first build downloads libdatachannel, Mbed TLS and miniupnpc. `--preset sanitize` builds the core with address and undefined-behaviour checks.

For Windows programs, build on Linux or WSL2 and copy the `.exe` files, which need nothing else installed:

```sh
sudo apt install g++-mingw-w64-x86-64-posix
cmake --preset windows-from-linux && cmake --build --preset windows-from-linux
```

The cloud service and browser pages need Node.js 22 and Clang's WebAssembly libraries:

```sh
sudo apt install wasi-libc libc++-18-dev-wasm32 libclang-rt-18-dev-wasm32
cd cloud && npm install && npm test
```

## Try it on one computer

```sh
cd cloud && npm run dev                                # leave this running
build/clang/gsf_host --service ws://localhost:8787     # in another terminal
```

Open <http://localhost:8787>, or the browser link that `gsf_host` prints. To add a player that builds things at random:

```sh
build/clang/gsf_join --service ws://localhost:8787 --room ROOM_ID --bot 1
```

On Windows, run `gsf_host.exe` on Windows itself rather than in WSL2, because WSL2 adds another layer of address translation that makes direct links less likely.

## Put it online

You need a free Cloudflare account.

```sh
cd cloud
npx wrangler login
npm run deploy
```

Then use `--service wss://game-sync.YOUR-NAME.workers.dev`. Anyone with this address can open rooms and matches.

### Cloudflare relay

Without the relay, a player who has no other way to reach the host cannot join. Cloudflare gives 1,000 GB of relay traffic a month and **bills for more, with no spending cap of its own**. The Worker therefore stops giving out relay access at 500 GB (`RELAY_MONTHLY_LIMIT_GB`), and whenever it cannot read the usage. This limit has not been checked against Cloudflare's live usage figures, so watch them after turning it on.

1. In the Cloudflare dashboard, create a TURN key under Realtime, and an API token with the *Account Analytics: Read* permission.
2. Store the four secrets with `npx wrangler secret put NAME`:

   | Name | Value |
   | --- | --- |
   | `TURN_KEY_ID` | the TURN key's id |
   | `TURN_KEY_API_TOKEN` | the TURN key's API token |
   | `CF_ACCOUNT_ID` | your account id |
   | `CF_ANALYTICS_TOKEN` | the API token from step 1 |

3. Set `RELAY_ENABLED` to `"true"` in `wrangler.jsonc` and deploy again.

## How a player connects

Each step is tried only if the one before fails:

1. **Directly**, on the same network, over IPv6, or by hole punching. `gsf_host` also asks its router over UPnP to open a port. Use `--no-upnp` to turn that off, or `--port` (and `--public-port`) for a port you opened by hand.
2. **Through another player** who started `gsf_join --relay`. This opens six ports on that player's router, shows their internet address to the player they help, and uses their upload. The packets stay encrypted from end to end.
3. **Through Cloudflare's relay**, if it is set up and below its limit.

## Write your own game

- **Real time:** implement `gsf::World` (`include/gsf/world.hpp`). Its rules matter: every computer must get the same result, so use integers only. See `games/factory`. Then change the world used in `apps/` and `cloud/wasm/factory_client.cpp`.
- **Turn based:** implement `gsf::TurnGame` (`include/gsf/turn_game.hpp`), and name it in `cloud/wasm/abi.cpp`. See `games/cards`.

| Folder | Contents |
| --- | --- |
| `include/gsf`, `src` | The sync core. It knows nothing about networks. |
| `net` | Direct links, router ports, relay through a player |
| `apps` | `gsf_host` and `gsf_join` |
| `games` | The sample games |
| `rooms` | Turn-based rooms on Firebase or Cloudflare for the Godot client; see its [README](rooms/README.md) and the [platform comparison](rooms/PLATFORMS.md) |
| `cloud/src`, `cloud/wasm` | The Worker: lobby, connection setup, relay limit, matches |
| `cloud/public` | The browser pages |
| `docs`, `out` | Study documents; build output (not tracked) |
| `godot` | Godot 4.8 client and ENet dedicated server for the real-time mode; see its [README](godot/README.md) |

## Tests

| Command | Checks |
| --- | --- |
| `ctest --preset clang` | Sync core and both games |
| `npm test` in `cloud` | The Worker |
| `node cloud/test/browser.mjs` | Both games in Chromium |
| `sudo node cloud/test/e2e.mjs` | A full session of five, a broken link, the Cloudflare relay's stand-in |
| `sudo node cloud/test/router.mjs` | Hole punching, UPnP and relay through a player, with simulated routers |

The last three list what they need at the top of the file. Run them one at a time.

## Play the Godot real-time mode online

The Godot server speaks UDP, which web tunnels do not carry. A host can take WebSocket players too, through a bridge inside the game. Run these from this folder, with `godot` standing for your Godot console program, after [building](godot/README.md).

On one computer, without any account:

```powershell
godot --path godot\framework-testing -- --host --web --name=ann
godot --path godot\framework-testing -- --join=ws://127.0.0.1:8910 --name=bob
```

Through [ngrok](https://ngrok.com), with the host running as above (first stop other agents that use your free address):

```powershell
ngrok http 8910
# the other player, with the address ngrok prints:
godot --path godot\framework-testing -- --join=https://YOUR-NAME.ngrok-free.dev --name=bob
```

Anyone who has the address can join, so close the tunnel after playing. The free plan sends 1 GB a month, about 45 to 85 hours of five players by estimate, and stops without billing when it is used up.

The local Firebase and Cloudflare emulators cover the card rooms, not this mode; see [local test setup](docs/local-test-setup.html). [Real-time play online](docs/realtime-online.html) compares the providers and has the full steps.

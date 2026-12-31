# Game sync framework

A C++20 framework that keeps a game world in sync between about five players, built with Clang for Windows x86-64 and Linux amd64 (including WSL2). It has two modes:

- **Player-hosted, real time.** One player's computer runs the game, and the others connect to it directly. For games like Factorio or Mindustry. The session ends when the host leaves.
- **Cloud-hosted, turn based.** A free Cloudflare Worker runs the match. For board and card games with a few actions per second at most.

Study documents, open in a browser: [how it works](docs/how-it-works.html), [repair and traffic](docs/sync-repair-and-traffic.html), [local test setup](docs/local-test-setup.html), [real-time play online](docs/realtime-online.html). Also: [Cloudflare with and without a card](docs/cloudflare-costs.md).

Both modes accept browser players. Two sample games are included: a small factory with miners, belts and assemblers, and the card game Crazy Eights.

## Status

| Part of the design | State |
| --- | --- |
| Sync, catch-up after a break, desync check and repair | Done |
| Direct links by hole punching | Done |
| Router port, by UPnP or by hand | Done for the host |
| Relay through another player | Done; the relaying player uses `gsf_join --relay` and needs UPnP |
| Relay through Cloudflare, with limits that delete its key | Done; off until you set it up |
| Lobby and cloud-hosted matches | Done |
| Browser players for both modes | Done |
| Godot client and dedicated server | Done, on Windows |
| Everything on one Oracle Cloud machine | Built; [not yet run on a real one](oracle/README.md) |
| Guards against cloud charges | Done; see [guard](guard/README.md) |

Not tested yet:

- a real Cloudflare deployment. The Worker was tested in Cloudflare's local runtime, and the relay with a local TURN server and a fake usage service. Cloudflare's TURN and SFU services themselves were tried from a browser, without the Worker;
- the relay's limits against Cloudflare's live usage figures;
- two real homes. The tests simulate home routers on one Linux computer;
- a real private network such as Radmin VPN or Tailscale, or a real ngrok tunnel;
- browsers other than Chromium.

Tested on real Windows on 2026-12-28, with both players on one computer: the core's tests, `gsf_host` with `gsf_join`, and the Godot client.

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

Without the relay, a player who has no other way to reach the host cannot join. It serves `gsf_host` with native and browser players; the Godot server does not use it.

Cloudflare gives 1,000 GB of relay traffic a month, needs a payment card to turn it on, and **charges $0.05 for each GB above that, with no hard stop of its own** ([what a card adds](docs/cloudflare-costs.md)). The Worker therefore stops far below that:

| Guard | What it does |
| --- | --- |
| Monthly limit, 100 GB (`RELAY_MONTHLY_LIMIT_GB`, never above 500) | Refuses new players near the limit. At the limit it stops the relay |
| Daily limit, 5 GB (`RELAY_DAILY_LIMIT_GB`) | The same, so a problem is caught within a day |
| Per player, 200 MB for an hour's access | Revokes that player's access, which is not immediate (see below). Normal play needs about 25 MB an hour |
| At most 10 relayed players, 8 in one room | Refuses more |
| Relay code | Only rooms whose host knows the code can use the relay |
| Traffic the Worker did not allow, above 1 GB in the month | Stops the relay, because a key must have leaked |
| Any stop: a limit, leaked traffic, unreadable usage, or by hand | **Deletes every TURN key and SFU app in the account**, other projects' included, since they all spend the same 1,000 GB |
| Usage cannot be read | Refuses new players at once. After 15 minutes, stops the relay for good |
| Emergency stop not proven to work | Refuses to start |

Usage is read from Cloudflare every five minutes. A stop is final for that key: the relay stays off until you set up a new one.

**What this cannot promise: a stop is not immediate.** Tried on the live service on 2027-01-01:

| After | New relay with access already given out | Open connection |
| --- | --- | --- |
| Revoking it, 10 and 30 seconds later | Still opens | Still carries |
| Deleting the key, 5 and 30 seconds later | Still opens | Still carries |

New access from the deleted key was still given out right after the delete, and was refused some minutes later. A deleted SFU app was refused at once. What does bound the use is that access expires after an hour and Cloudflare bills nothing after that. At the 100 Mbps or so it allows one client, 10 players could move about 450 GB in that hour, which the gap between 100 and 1,000 GB covers. Cloudflare's usage figures may also be late. The Worker's limits were tested with a stand-in. Traffic from the SFU shares the 1,000 GB but is not counted here, so do not use both.

To set it up:

1. Activate Realtime in the Cloudflare dashboard and create a TURN key. Stay on the Workers Free plan.
2. Create an API token for your account with the permissions *Account Analytics: Read* and *Realtime: Edit* (older name: *Calls*). Do not give it any billing permission.
3. Think of a relay code of at least 16 characters, for example from `openssl rand -hex 16`.
4. In `cloud`, store the five secrets with `npx wrangler secret put NAME`. Never put them in a file in this repository.

   | Name | Value |
   | --- | --- |
   | `TURN_KEY_ID` | the TURN key's id |
   | `TURN_KEY_API_TOKEN` | the TURN key's secret |
   | `CF_ACCOUNT_ID` | your account id |
   | `RELAY_API_TOKEN` | the API token from step 2 |
   | `RELAY_HOST_CODE` | the relay code |

5. Set `RELAY_ENABLED` to `"true"` in `wrangler.jsonc` and run `npm run deploy`.
6. Start the host with `--relay-code CODE`. It prints `relay allowed`.

Open `https://YOUR-SERVICE/usage.html` to see the use so far, or to stop the relay at once with the code. After the first relayed game, compare it with the usage in the Cloudflare dashboard. If the two differ, stop the relay. When you no longer need the relay, delete the TURN key too.

The Worker watches only while it is deployed with its secrets. Outside it, `node guard/free-only.js` **deletes every TURN key and SFU app in the account**. While you use the relay, run it with `--keep-keys`, or `--check` to only look.

## Play over a private network

Friends can join one private network and play as if they were in one house. This needs no Cloudflare account and no payment card, and the network's own relay helps when a direct link fails.

| Tool | Free for | Runs on |
| --- | --- | --- |
| [Radmin VPN](https://www.radmin-vpn.com/) | Any number of players | Windows only |
| [Tailscale](https://tailscale.com/pricing) | 6 users, not for business | Windows, Linux, phones and more |

Choose Radmin VPN if everyone is on Windows, and Tailscale otherwise. With WSL2, install Tailscale [on Windows only](https://tailscale.com/docs/install/windows/wsl2).

- **Godot:** the host presses **Host**, and the others join with the host's private network address. The host allows UDP 7777 in Windows Firewall.
- **`gsf_host` and browser players:** the host runs the service too, with `npx wrangler dev --ip 0.0.0.0` in `cloud`, and allows TCP 8787 and `gsf_host` in the firewall. The others use `--service ws://HOST-ADDRESS:8787`, or open `http://HOST-ADDRESS:8787`.

There is no password on these servers, so whoever is in the network can join: give the network a strong password. The second way was tested in a simulated network without internet; a real VPN was not tried.

## How a player connects

Each step is tried only if the one before fails:

1. **Directly**, on the same network, over IPv6, or by hole punching. `gsf_host` also asks its router over UPnP to open a port. Use `--no-upnp` to turn that off, or `--port` (and `--public-port`) for a port you opened by hand.
2. **Through another player** who started `gsf_join --relay`. This opens six ports on that player's router, shows their internet address to the player they help, and uses their upload. The packets stay encrypted from end to end.
3. **Through Cloudflare's relay**, if it is set up, below its limits, and the host gave the relay code.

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
| `oracle` | Both modes on one free Oracle Cloud machine; see its [README](oracle/README.md) |
| `guard` | Scripts that keep the cloud accounts from billing; see its [README](guard/README.md) |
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

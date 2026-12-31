# Turn-based rooms over a shared database

Round-based games with no server of your own. The cloud holds one small shared
record per room and enforces who may read and write it. The player who hosts
runs the rules (the framework's C++ `gsf::TurnGame`, through GDExtension).
The player picks **Firebase** or **Cloudflare**, and **local emulator** or
**online**, in the Godot menu. Free-tier limits and billing risks are compared
in [PLATFORMS.md](PLATFORMS.md).

## Design

| Considered | Why / why not |
| --- | --- |
| **Host player referees, cloud is a database (chosen)** | Same on both backends, no billing account, a new game is written once in C++. The host's computer sees every card, so a dishonest host can cheat. |
| Cloud function referees | Cheat-proof. Firebase Cloud Functions needs the pay-as-you-go plan. The existing `cloud/` Worker already does this on Cloudflare, for browser players. |
| Every player runs the rules | Needs secret cards to be hidden by cryptography. Far more work. |

A room is:

| Path | Written by | Read by | Holds |
| --- | --- | --- | --- |
| `meta` | host, once | anyone signed in | host id, game, seats |
| `inbox/sN` | the player in seat N | host, that player | name, latest move and its number |
| `views/sN` | host | that player, host | what seat N may see |

Each player follows one path (`views/sN`), the host follows `inbox`. A move is
written to `inbox`, the referee applies it and writes new views; the view says
whether the move was accepted. The same checks exist twice, in
`firebase/database.rules.json` and `cloudflare/src/index.ts`, and
`test/conformance.mjs` runs against both. Change all three together.

## Run locally

Needs Node.js 22.19 or later, and two command line tools installed globally:

```powershell
npm install -g firebase-tools cf
```

`firebase-tools` 16 also needs JDK 25 on `PATH`. The Cloudflare folder still has
its own `npm install`: `cf dev` runs a `wrangler` that the project itself
declares. `npm run check` there also needs a global `typescript`.

In one PowerShell window, from `Game-Sync-Framework`:

```powershell
cd rooms\firebase
npm run dev        # leave running
```

In another:

```powershell
cd rooms\cloudflare
npm install
npm run dev        # leave running
```

Then build the extension ([godot/README.md](../godot/README.md)), open the Godot
project, run it and press **Card rooms**. The host presses *Host a room*; the
others type the six-letter code. From a command line:

```powershell
godot --path godot\framework-testing res://rooms/cards.tscn -- --backend=cloudflare --host --game=goofspiel --seats=2
godot --path godot\framework-testing res://rooms/cards.tscn -- --backend=cloudflare --join=CODE
```

## Test

| Command | Checks |
| --- | --- |
| `npm test` in `firebase` (stop `npm run dev` first) | Access rules, in the emulators |
| `node ../test/conformance.mjs cloudflare` in `cloudflare`, with `npm run dev` running | The same rules on the Worker |
| `godot --headless --path godot/framework-testing -s res://tests/rooms_test.gd` with both running | Full games of both kinds on both backends, and the Card3D table |

## Put it online

Not done or tested yet. Anyone who learns the address can open rooms and use up
the free allowance.

**Cloudflare** (uses your `cf` sign-in):

```sh
cd rooms/cloudflare && npm run deploy
```

Put `wss://gsf-rooms.YOUR-NAME.workers.dev` in
`godot/framework-testing/rooms/backends.gd` under `cloudflare` / `online`.

**Firebase**: use a new project, because deploying replaces the database rules
of the project you name.

1. `firebase projects:create YOUR-ID`
2. In the console: create a Realtime Database (start locked), enable
   **Anonymous** sign-in under Authentication, and register a web app to get the
   API key. Do not link a billing account.
3. `cd rooms/firebase && firebase deploy --only database --project YOUR-ID`
4. Put the database URL and API key in `backends.gd` under `firebase` /
   `online`, and leave `namespace` empty.

## Add a game

1. Implement `gsf::TurnGame` (`include/gsf/turn_game.hpp`), with tests; see
   `games/goofspiel` for simultaneous turns and `games/cards` for taking turns.
2. Add one line to `godot/native/extension/gsf_turn_game.cpp` and the file to
   `godot/native/SConstruct`.
3. Teach `rooms/cards.gd` to lay out its view.

A view may be at most 4096 characters and a move 64.

## Limits

- The host must stay: if the host quits, the room cannot continue.
- Closing the game loses your seat. A dropped connection reconnects by itself.
- Rooms the host never closes stay in Firebase until you delete them. Cloudflare
  removes them after a day without changes.
- Only Windows can host, because the extension is only built for Windows.
- Not tested: a real deployment, two separate computers, a reconnect in the
  Godot client, and Firebase's hourly token renewal.

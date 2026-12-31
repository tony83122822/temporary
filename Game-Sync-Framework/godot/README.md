# Game sync framework on Godot 4.8

The framework's real-time mode, with a C++ dedicated server and a Godot client
that reuses the same C++ through GDExtension.

```
player's machine                               other players
+--------------------------------+            +----------------------+
| gsf_server.exe  (gsf::Host)    |<-- ENet -->| Godot + GsfClient    |
| Godot + GsfClient (gsf::Client)|    UDP     | (gsf::Client)        |
+--------------------------------+            +----------------------+
```

| Folder | Contents |
| --- | --- |
| `..` | The framework. Its sync core and factory game are used unchanged |
| `native/server` | Dedicated server: `Host` + `Factory` over ENet |
| `native/extension` | `GsfClient`: `Client` + `Factory` exposed to GDScript |
| `framework-testing` | Godot project: `client/` (network), `main.gd` (input, drawing), `tests/` |

All commands below run from this folder.

## Build

Needs Windows x86-64, Python with SCons 4.11.1, and llvm-mingw with its `bin`
folder on `PATH` (or `MINGW_PREFIX` set). Visual Studio 2022 also works.

Fetch the two dependencies once:

```powershell
git clone --depth 1 --branch 10.0.1-stable https://github.com/godotengine/godot-cpp.git native/godot-cpp
git clone --depth 1 --branch v1.3.18 https://github.com/lsalzman/enet.git native/enet
```

Then:

```powershell
cd native
scons                  # LLVM-Clang (default)
scons use_mingw=no     # MSVC
```

Both write the same file names into `framework-testing/bin`, so the last build
wins. Object files and test programs go to `../out/native`; exported games go to
`../out/export`. Register the extension once on a fresh checkout (no `.godot` folder),
either by opening the project in the editor or with:

```powershell
Godot_v4.8-stable_win64_console.exe --headless --path framework-testing --editor --quit-after 300
```

Do not use `--import` for this first run. Godot 4.8 crashes on it (access
violation, no error line) with any godot-cpp extension, including an empty one.

## LLVM-Clang toolchain

What changed compared with godot-cpp's default on Windows (MSVC):

- `native/SConstruct` builds with llvm-mingw unless `use_mingw=no` is given. It
  finds the compiler on `PATH` and stops with a message if there is none, so it
  never falls back to another compiler unnoticed.
- No source changes were needed. The DLL and server need no extra runtime files.
- One framework test (`tests/factory_test.cpp`) called the random generator
  twice in one argument list. Compilers order that differently, so it failed
  under MSVC. The calls are now separate statements.

Checked with clang 23.1.8 (llvm-mingw, ucrt): no warnings, all tests pass, same
world hash as MSVC, and an MSVC server works with an LLVM client. Debugging an
LLVM build with Visual Studio was not tried; expect to need `lldb`.

## CPU load during builds

godot-cpp uses all logical processors but one, which pins the CPU.
`native/SConstruct` lowers that to half.

- Change it for one build: `scons -j6`.
- Other SCons builds, including `native/godot-cpp` on its own:
  `$env:SCONSFLAGS = "-j10"`.
- A CPU throttling tool is not required. One such as BES can still slow a
  compiler down, but it limits each matching process separately and only finds
  new ones about twice a second (from reading its source; not tested).

## Play

- Run the project (F5) and press **Host**. This starts `gsf_server.exe` in its
  own console and joins it. The server stops when this player quits.
- Another player presses **Join** with the host's address, or:
  `Godot_v4.8-stable_win64_console.exe --path framework-testing -- --join=ADDRESS --name=bob`
- To keep a server running independently of any player:
  `framework-testing\bin\gsf_server.exe --report` (add `--help` to list the
  options).

Keys: WASD walk, 1-4 pick a building, R turn it, left click build, right click
remove, X drop or restore the link (shows replay), C corrupt the tile under the
mouse (shows desync repair).

To play over the internet without opening a router port, host with
`-- --host --web`, run `ngrok http 8910`, and join with the address it prints.
See [real-time play online](../docs/realtime-online.html).

## Test

```powershell
Godot_v4.8-stable_win64_console.exe --headless --path framework-testing -s res://tests/sync_test.gd
Godot_v4.8-stable_win64_console.exe --headless --path framework-testing -s res://tests/bridge_test.gd
..\out\native\tests\factory_test.exe
..\out\native\tests\sync_test.exe
```

The Godot test also drives the demo scene's keys and clicks, and fails if the
engine logs any error or warning, even when every check passes.

## Card rooms (turn based)

The **Card rooms** button opens a [Card3D](framework-testing/addons/card_3d) 4.0.0
table (MIT, by Tyson Decker) for Crazy Eights and Goofspiel over Firebase or
Cloudflare, with no dedicated server. See [../rooms/README.md](../rooms/README.md)
for setup and tests (`tests/rooms_test.gd`).

## Limits

- No hole punching, UPnP or lobby. For internet play, forward UDP 7777 on the
  router, or use a web tunnel with `--web`.
- No password and no encryption. Anyone who can reach the port can join.
- No client prediction: your own buildings appear after a round trip.
- Turn-based mode, browser players and save files are not ported.
- Windows x86-64 only, debug library only. In an exported game the **Host**
  button does not find the server; run `gsf_server.exe` yourself and use
  **Join**.

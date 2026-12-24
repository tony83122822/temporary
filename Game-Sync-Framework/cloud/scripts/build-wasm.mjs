// Compiles the C++ game core to WebAssembly with Clang.
// Linux or WSL2: apt install clang lld wasi-libc libc++-18-dev-wasm32 libclang-rt-18-dev-wasm32
// Windows: install wasi-sdk and set WASI_SDK to its folder.
import { spawnSync } from "node:child_process";
import { mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const cloud = dirname(dirname(fileURLToPath(import.meta.url)));
const root = dirname(cloud);
const sdk = process.env.WASI_SDK;
const clang = sdk ? join(sdk, "bin", "clang++") : (process.env.CXX ?? "clang++");

mkdirSync(join(cloud, "build"), { recursive: true });
const result = spawnSync(
  clang,
  [
    "--target=wasm32-wasi",
    ...(sdk ? [`--sysroot=${join(sdk, "share", "wasi-sysroot")}`] : []),
    "-std=c++20", "-O2", "-fno-exceptions", "-fno-rtti", "-Wall", "-Wextra",
    "-mexec-model=reactor", "-Wl,--strip-all",
    `-I${join(root, "include")}`,
    join(cloud, "wasm", "abi.cpp"),
    join(root, "games", "cards", "cards.cpp"),
    "-o", join(cloud, "build", "game.wasm"),
  ],
  { stdio: "inherit" },
);
if (result.error) console.error(`Could not run ${clang}: ${result.error.message}`);
process.exit(result.status ?? 1);

#!/usr/bin/env bash
# Builds the server, runs the core's tests and fetches workerd into ./build.
# Changes nothing outside this folder. Run from the unpacked bundle; setup.sh
# does, and it also works on any 64-bit Ubuntu 24.04 with g++.
set -euo pipefail
cd "$(dirname "$0")"

# The dedicated server, and the core's own tests built the same way.
mkdir -p build/obj build/tests
enet_flags="-DHAS_SOCKLEN_T -DHAS_POLL -DHAS_FCNTL -DHAS_MSGHDR_FLAGS -DHAS_GETADDRINFO -DHAS_INET_PTON -DHAS_INET_NTOP"
for name in callbacks compress host list packet peer protocol unix; do
  gcc -O2 $enet_flags -Ienet/include -c "enet/$name.c" -o "build/obj/enet_$name.o"
done
cxx="g++ -std=c++20 -O2 -Iinclude -Igames/factory -Igames/cards -Igames/goofspiel -Iapps -Ienet/include"
core="src/host.cpp games/factory/factory.cpp"
for test in factory_test sync_test cards_test goofspiel_test; do
  $cxx $core src/client.cpp games/cards/cards.cpp games/goofspiel/goofspiel.cpp "tests/$test.cpp" -o "build/tests/$test"
  "build/tests/$test" >"build/tests/$test.log" 2>&1 || { cat "build/tests/$test.log"; echo "$test FAILED"; exit 1; }
  echo "$test passed"
done
$cxx $core server/gsf_server.cpp build/obj/enet_*.o -o build/gsf_server

# workerd, the version and checksum pinned by rooms/cloudflare/package-lock.json.
read -r _ url sum < <(grep "^$(uname -m) " workerd.txt)
curl -fsSL "$url" -o build/workerd.tgz
[ "$(openssl dgst -sha512 -binary build/workerd.tgz | base64 -w0)" = "${sum#sha512-}" ] || { echo "workerd checksum mismatch"; exit 1; }
tar -xzf build/workerd.tgz -C build package/bin/workerd

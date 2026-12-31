# The card rooms on your own machine: workerd, Cloudflare's open-source runtime,
# running the same Worker as rooms/cloudflare. rooms.js is that Worker bundled
# into one file (deploy.ps1 does it). Room data is kept in ./data.
using Workerd = import "/workerd/workerd.capnp";

const config :Workerd.Config = (
  services = [
    (name = "rooms", worker = .rooms),
    (name = "data", disk = (path = "data", writable = true)),
  ],
  # Only this machine can connect; Caddy adds TLS in front.
  sockets = [(name = "http", address = "127.0.0.1:8787", http = (), service = "rooms")],
);

const rooms :Workerd.Worker = (
  modules = [(name = "rooms.js", esModule = embed "rooms.js")],
  compatibilityDate = "2026-08-01",
  durableObjectNamespaces = [(className = "Room", uniqueKey = "gsf-rooms-room", enableSql = true)],
  # Marked experimental by workerd: a newer version may change the file format.
  durableObjectStorage = (localDisk = "data"),
  bindings = [(name = "ROOMS", durableObjectNamespace = "Room")],
);

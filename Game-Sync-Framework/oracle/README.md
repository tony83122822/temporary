# Both game modes on one Oracle Cloud Always Free machine

| Mode | What runs there | Address |
| --- | --- | --- |
| Real-time | `gsf_server` (the C++ dedicated server, built for Linux) | `IP`, UDP 7777 |
| Turn-based card rooms | The Worker from `rooms/cloudflare`, run by [`workerd`](https://github.com/cloudflare/workerd), with Caddy for TLS | `wss://IP-WITH-DASHES.sslip.io` |

`rooms/cloudflare/src/index.ts` is used unchanged, so the access rules exist
once and the Godot client speaks the same protocol.

## Status

Tested on 2026-12-31: `build.sh` in an Ubuntu 24.04 container (the core's tests
pass), then from Windows against it the room rules (8 of 8), the card games
through the Oracle backend, and two game clients on the real-time server with
no desync. The network part of `deploy.ps1` ran on a real account.

**Not yet run: everything on a real machine** (`setup.sh`, the copy over SSH,
TLS). Oracle's Osaka region had no free capacity for either shape.

## Deploy

Needs a configured OCI CLI (`oci setup config`), ENet cloned into
`godot/native/enet` and `npm install` run in `rooms/cloudflare`. From
`Game-Sync-Framework`:

```powershell
powershell -File oracle\deploy.ps1
```

It creates a network and one `VM.Standard.A1.Flex` (1 OCPU, 6 GB; the Always
Free allowance is 2 and 12), then installs both services. It prints the two
addresses at the end. Oracle often answers `Out of host capacity`: add
`-Tries 100` to keep asking for about eight hours, or use
`-Shape VM.Standard.E2.1.Micro`. Run it again after changing the server or the
Worker, or when your own internet address changes (SSH is open only to it).

The SSH key is `~/.ssh/gsf_oracle`, made on the first run.

## Refuse anything paid

```powershell
powershell -File oracle\free-only.ps1          # add -Check to only look
```

It puts the quota `gsf-free-only` on the account: no compute, database, storage
or load balancer beyond the Always Free allowance, and no paid services. It was
accepted by a Free Tier account on 2026-12-31 and read back as 0 for paid
shapes. Creating a free Autonomous Database under it has not been tried. To lift
it, delete the quota in the console.

## Play

- Real-time: `godot --path godot\framework-testing -- --join=IP --name=ann`
- Card rooms: put the `wss://` address in `rooms/backends.gd` under `oracle` /
  `online`, or set `GSF_ORACLE_URL` to it, then choose **Oracle** and **Online**.

## Look after it

```powershell
ssh -i ~/.ssh/gsf_oracle ubuntu@IP
systemctl status gsf-server gsf-rooms caddy
journalctl -u gsf-server -f        # statistics every 5 seconds
```

Room data is in `/var/lib/gsf-rooms`. Ubuntu installs security updates itself;
other updates are yours to make.

To remove everything, terminate the instance `gsf` in the console and delete the
network `gsf-vcn`.

## Before you give the address out

- **Anyone who has it can use it.** The real-time server has no password; the
  first five players to arrive get the seats. Anyone can open card rooms.
- **No rate limit** on the real-time server's snapshot and repair requests, so a
  hostile player can make it upload continuously. Card rooms do limit messages.
- **Real-time traffic is not encrypted.** Card rooms use TLS.
- **Billing:** a Free Tier account is not charged. After upgrading to Pay As You
  Go, anything past the free allowance is, and there is no spending cap; run
  `free-only.ps1` first.
- **Idle machines** may be reclaimed: Oracle counts under 20% use over 7 days,
  which a quiet game server is.
- **`workerd` storage is experimental.** A newer version may not read old rooms;
  they expire after a day anyway. The version is pinned by
  `rooms/cloudflare/package-lock.json`.
- **`sslip.io` is a free public DNS service**, not run by you or Oracle. For
  anything lasting, point a domain of your own at the machine.

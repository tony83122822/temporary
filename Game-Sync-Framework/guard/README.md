# Keeping the cloud accounts free

Two layers. The account side is the hard stop; the agent hook only makes sure an
AI agent does not loosen it, or start something billable, on its own.

## Account side

| Service | What stops a bill |
| --- | --- |
| Oracle Cloud | Free Tier takes no charges. `oracle/free-only.ps1` adds quotas that refuse paid shapes and services even after an upgrade |
| Cloudflare | The Free plan fails requests instead of charging. `free-only.js` adds spend limits that block Workers and Durable Objects at one cent, and deletes TURN keys and SFU apps. The relay in `cloud/` also stops itself |
| Firebase | Spark holds no payment details. There is no limit to set: the stop is that no project has a billing account, which `free-only.js` checks |

```sh
node free-only.js              # sets limits, DELETES every TURN key and SFU app
node free-only.js --keep-keys  # sets limits, only reports keys and apps
node free-only.js --check      # changes nothing; exit code 1 if something can bill
```

**Realtime (TURN relay and SFU)** bills past 1,000 GB a month once a card is on
file, and no Cloudflare limit covers it. With no TURN key and no SFU app nothing
can be relayed, so the script deletes them. While you use the relay, the Worker in
`cloud/` is what stops it: it reads the account's usage every five minutes and,
on any stop, deletes every TURN key and SFU app, other projects' included.
Deleting does not cut connections that are already open.

Cloudflare's spend limits (beta) cover **only** Workers and Durable Objects, not
R2, KV, Workers AI or other products, and take a while to act, so
spending can run slightly past them. They can be removed by anyone who can sign
in. The script reads Firebase billing through `firebase-tools`' own library,
which a new version may change.

Oracle quotas limit what can be **created**. They do not cap traffic or requests
on something that already exists, and an account administrator can delete them.

## Agent hook

`block-paid-services.js` runs before every command an agent makes.

| Agent | When something may cost money |
| --- | --- |
| Claude Code | asks you, also in auto mode |
| Codex | refuses (Codex hooks cannot ask); run the command yourself |

```sh
node install.js      # copies to ~/.agent-guard and registers both
node test-guard.js
```

Codex skips a new hook until you trust it: open `/hooks` in Codex once.

It covers creating, deploying, upgrading and billing commands of `oci`, `gcloud`,
`aws`, `az`, `firebase`, `cf`, `wrangler`, `vercel`, `terraform`, `pulumi`,
`heroku`, `fly` and `doctl`; writing calls to cloud APIs; `deploy*` and
`provision*` scripts; changing or deleting Cloudflare billing settings; billing
pages opened through browser tools; create and deploy tools of cloud MCP servers;
and changes to the guard or hook settings, re-installing included.

**It reads command text, so it is not a sandbox.** A program that calls a
provider's API by another route, or a script with another name, passes. Clicks
inside a web console that is already open pass too. To remove it, delete its
entry from the two settings files.

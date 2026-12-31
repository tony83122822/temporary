# Firebase, Cloudflare or Oracle for this framework

Read from each provider's documentation on 2026-12-26. Limits change; check the
pricing pages before relying on a number.

## Short answer

| | Firebase (Spark) | Cloudflare (Workers Free) | Oracle Cloud (Always Free) |
| --- | --- | --- | --- |
| Fits "database only, no server of mine" | Yes | Yes | No, you run the server (`oracle/`) |
| Card needed to start | No | No; [only for extras](../docs/cloudflare-costs.md) such as the TURN relay | Yes, for most users |
| At the free limit | That product stops until next month | Requests fail until 00:00 UTC | Depends on the resource; see below |
| Can the free setup bill you | No, unless the project is moved to Blaze | No, unless you subscribe to Workers Paid | Not until you upgrade to Pay As You Go |
| Hard spending cap once paying | Not for the database | Yes, a Workers spending limit | None described in the pages read |
| Implemented here | Yes | Yes | Yes; not yet run on a real machine |

## Firebase (Realtime Database and anonymous sign-in)

**For:** the database, access rules and live updates are all built in; no server
code; a web console; a local emulator for tests.

**Against:** rules are a small language of their own and easy to get wrong;
about 100 players at once on the free plan; any server code (Cloud Functions)
needs the paid plan.

Free (Spark):

| Item | Limit |
| --- | --- |
| Simultaneous connections | 100 (this design uses one stream per player) |
| Stored | 1 GB |
| Downloaded | 10 GB a month |
| Sign-in | 50,000 monthly users listed; no separate anonymous figure found |

Estimate, not measured: with connection overhead counted, a move costs about
10 KB of download, so 10 GB is on the order of a million moves a month.

**Billing risk: low on Spark.** No payment details are held, and passing a limit
shuts the product off for the rest of the month for every app in the project.
The project moves to the paid Blaze plan if you link a billing account or use
some Google Cloud services in it. On Blaze the database costs $5 per GB stored
and $1 per GB downloaded beyond the free amounts, with **no hard cap**: budget
alerts only send mail, and Google's spend caps cover some products (functions,
for one) but not the database.

## Cloudflare (Worker and Durable Object with SQLite)

**For:** one object per room gives ordering and isolation for free; idle rooms
cost nothing; WebSocket messages are counted at 20 to 1; the same account can
run server-side rules later (the `cloud/` folder already does); going past a
free limit returns errors, never a bill.

**Against:** access rules are code you write and must test; no ready-made
sign-in (here a player is a random secret); the `cf` tool is still in beta.

Free:

| Item | Limit per day |
| --- | --- |
| Requests (Worker, and Durable Object) | 100,000 each |
| Durable Object duration | 13,000 GB-s |
| Rows written / read | 100,000 / 5,000,000 |
| Stored (total) | 5 GB |

Rows written run out first. A move in an *n*-player game writes about *n* + 2
rows (the move, *n* - 1 views, and the two expiry-alarm resets), so roughly
25,000 two-player moves or 14,000 five-player moves a day.

**Billing risk: very low on Free.** Past a limit, operations return errors.
On Workers Paid (from $5 a month) overage is charged, and you can set a spending
limit that blocks new requests at a threshold; it can interrupt every Worker on
the account, and stored-data charges continue.

Separate warning for the existing `cloud/` relay: Cloudflare's TURN relay
**bills** past 1,000 GB a month with no cap of its own. These rooms do not use it.
The relay's Worker deletes every key long before that (not an immediate cutoff,
see the [main README](../README.md)), and
[`guard/free-only.js`](../guard/free-only.js) deletes any key or SFU app left.

## Oracle Cloud Infrastructure

Implemented in [`oracle/`](../oracle/README.md): one free machine runs the
dedicated server and the Cloudflare Worker (under `workerd`). On 2026-12-31 the
Osaka region had no capacity for either free shape.

There is no hosted database with per-player rules and push
updates like the two above, as far as the pages read show, so using it here
means running your own program: the thing this design avoids.

**For:** generous free hardware, which can run the real-time mode's dedicated
server.

| Always Free item | Allowance |
| --- | --- |
| AMD micro VMs | 2, each 1/8 OCPU and 1 GB |
| Ampere A1 (Arm) | 2 OCPUs and 12 GB in total |
| Block / object storage | 200 GB / 20 GB |
| Autonomous Database | 2, each 1 OCPU, 20 GB, 20 sessions |
| NoSQL Database | 133 million reads and writes a month, 3 tables of 25 GB |
| Outbound data | 10 TB a month |

**Against:** you operate the machine, its updates and its security; idle free
machines (under 20% use for 7 days) may be reclaimed; free shapes are sometimes
out of capacity; resources are tied to your home region.

**Billing risk: none while the account stays Free Tier, real after upgrading.**
The card is not charged unless you upgrade. After the 30-day, $300 trial, paid
resources are reclaimed. On Pay As You Go anything above the free allowance is
billed, and there is no spending cap. Compartment quotas stop the creation of
paid resources (see *Stopping charges* below); they do not cap traffic on
something that already exists.

Not checked: whether API Gateway and Functions have free allowances, and
Oracle's marketing page and FAQ, which refused automated reading.

## Oracle without a machine of your own

Studied on 2026-12-31 for a Free Tier account in Osaka. Limits were read from
that account with the OCI CLI; another account or region may differ.

| Service | Available there | Use for this framework |
| --- | --- | --- |
| Autonomous Database with ORDS (REST) | 2 free | Turn-based rooms, or a lobby |
| Object Storage | 20 GB, 50,000 requests a month | Downloads, a web build, replays |
| Email Delivery, Notifications | Yes | Invitations and alerts only |
| Identity domains | 2 free | Sign-in with real accounts |
| Load balancers | Yes, but they need a server behind them | None |
| Functions, API Gateway, NoSQL, Queue, Streaming, Redis, Kubernetes | Limit 0 | None |

Container Instances is not on the Always Free list, so it is no free way around a
shortage of machines. Always Free NoSQL exists only in Oracle's Phoenix region.

**Turn-based rooms on Autonomous Database** are possible but not built. Tables
would hold the room, PL/SQL REST handlers would enforce the access rules (a
third copy of them), and the Godot client would get one more store that polls.
HTTPS comes with it. Against it:

- Oracle allows about 3 to 6 simultaneous users on a free database's web
  interface, then errors such as 429. That is one small room.
- No push to clients is known (not checked), so moves arrive at polling speed.
- A free database stops after 7 idle days and may be deleted after 90 days
  stopped.

**Object Storage as a room store fits badly:** at one poll every 2 seconds,
50,000 requests are about 28 player-hours a month, and it has no per-player rules.

**The real-time mode needs a program that keeps running and receives UDP.** Only
a machine does that. A database can at most be a lobby (room code to the host's
address) while a player's computer hosts.

So: keep turn-based play on Cloudflare or Firebase, and use Oracle for the
dedicated server when a free machine can be had.

Not verified: whether upgrading to Pay As You Go raises the zero limits.

## Stopping charges

| Service | What stops a bill |
| --- | --- |
| Oracle Cloud | Free Tier takes no charges. [`oracle/free-only.ps1`](../oracle/free-only.ps1) also refuses paid shapes and services by quota, even after an upgrade |
| Cloudflare | The Free plan fails requests instead of charging. [`guard/free-only.js`](../guard/free-only.js) also sets spend limits that block Workers and Durable Objects at one cent |
| Firebase | Spark holds no payment details. Do not link a billing account; the same script checks that none is linked |

AI agents working on this project can also be kept from turning anything paid on
without you: see [`guard/`](../guard/README.md).

## Recommendation

Start with **Cloudflare** for public play: free-plan failure is harmless, no
low connection ceiling like Spark's 100 appears in the pages read, and a paid
plan can still be capped. Use
**Firebase** when you want its console and ready-made sign-in, and stay on
Spark. Consider Oracle only for hosting the real-time dedicated server.

## Sources

- https://firebase.google.com/pricing
- https://firebase.google.com/docs/database/usage/limits
- https://firebase.google.com/docs/projects/billing/firebase-pricing-plans
- https://firebase.google.com/docs/projects/billing/avoid-surprise-bills
- https://developers.cloudflare.com/workers/platform/pricing/
- https://developers.cloudflare.com/workers/platform/limits/
- https://developers.cloudflare.com/durable-objects/platform/pricing/
- https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm
- https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier.htm
- https://docs.oracle.com/en-us/iaas/autonomous-database-serverless/doc/autonomous-always-free.html
- https://docs.oracle.com/iaas/Content/Quotas/Concepts/quota_policy_syntax.htm
- https://www.oracle.com/cloud/free/faq/

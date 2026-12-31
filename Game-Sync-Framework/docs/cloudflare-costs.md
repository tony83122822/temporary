# Cloudflare with and without a payment card

Read from Cloudflare's pages on 2026-12-31. Prices change; check the linked pages before relying on a number.

**Everything this framework needs is free without a card, except the TURN relay.** A [private network](../README.md#play-over-a-private-network) between friends does the relay's job without one.

## Free without a card

Past a limit, these fail or stop instead of charging. Daily limits reset at 00:00 UTC.

| Service | Free limit | Past it | Used here for |
| --- | --- | --- | --- |
| [Workers](https://developers.cloudflare.com/workers/platform/limits/) | 100,000 requests a day | Error 1027 | Lobby, connection setup, card rooms |
| [Durable Objects](https://developers.cloudflare.com/durable-objects/platform/pricing/) | 100,000 requests and 13,000 GB-s a day | Calls fail | Rooms and matches |
| [Static files](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/) | No request limit | - | Browser pages |
| [D1](https://developers.cloudflare.com/changelog/post/2026-09-01-d1-free-tier-limit-enforcement/) | 5M rows read, 100,000 written a day | Queries fail | Not used |
| [Workers KV](https://developers.cloudflare.com/workers/platform/pricing/) | 100,000 reads, 1,000 writes a day | Calls fail | Not used |
| [Workers AI](https://developers.cloudflare.com/workers-ai/platform/pricing/) | 10,000 Neurons a day | Calls fail | Not used |
| [Images](https://developers.cloudflare.com/images/pricing/) | 5,000 transformations a month | Error 9422 | Not used |

## What a card adds

A card raises none of the limits above. It allows these to be activated:

| Service | Free each month | Past it | Used here |
| --- | --- | --- | --- |
| [Realtime: TURN relay and SFU](https://developers.cloudflare.com/realtime/sfu/platform/pricing/) | 1,000 GB sent, shared | **Charged** $0.05 per GB | TURN only, off by default |
| [RealtimeKit](https://developers.cloudflare.com/realtime/realtimekit/platform/pricing/) (voice, video) | 10,000 participant minutes | **Charged** by the minute | No |
| [R2](https://developers.cloudflare.com/r2/pricing/) (files) | 10 GB, 1M writes, 10M reads | **Charged** | No |
| [Zero Trust](https://developers.cloudflare.com/cloudflare-one/setup/) with [Mesh](https://blog.cloudflare.com/mesh/) | 50 users, 50 nodes | Not stated | No. All traffic passes through Cloudflare |
| [Workers Paid](https://developers.cloudflare.com/workers/platform/pricing/) | Nothing | $5 a month at least, plus use | No |

**The relay needs the payment form.** The dashboard's "Activate Cloudflare Realtime" form covers TURN and SFU together. It asks for a card and for permission to charge use above the free amount, with $0 due on the day. [The guide to TURN credentials](https://developers.cloudflare.com/realtime/turn/generate-credentials/) does not mention this. Creating a key without the form was not tried.

## Keeping the bill at zero

- Stay on Workers Free, and activate only what you use.
- Cloudflare's [spending limits](https://developers.cloudflare.com/billing/manage/spend-management/) block only Workers and Durable Objects, and not at once. Budget alerts only send mail. **Nothing of Cloudflare's stops the relay**, so the Worker in `cloud/` does: see [its limits](../README.md#cloudflare-relay).
- With no TURN key and no SFU app, Realtime has nothing to bill. `node guard/free-only.js` deletes them all.
- The `cf` tool asks for billing access when it signs in, and [can activate paid plans](https://developers.cloudflare.com/changelog/product/cf/) once a card is on file. Use `cf auth logout` when done; [`guard/`](../guard/README.md) makes AI agents ask first.
- A card with a low limit of its own is a last line of defence. It stops a payment, not the debt.

By estimate, five players use 1 GB in 45 to 85 hours. Normal play will not come near 1,000 GB, so the danger is a leaked key.

## Tried on the live service

On 2027-01-01, from a browser and without the Worker: TURN and SFU both carried messages, with about 60 ms round trip over TURN. Revoking access or deleting the key did not cut anything off within 30 seconds; see the [README](../README.md#cloudflare-relay).

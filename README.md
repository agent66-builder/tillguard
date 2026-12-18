# TillGuard — policy-guarded agent payments on Stellar

AI agents got wallets in 2026. What they did not get is a spending limit.

TillGuard is a small, working payment layer for AI agents on Stellar: the
agent holds a key and can pay for API access in the x402 style (HTTP 402 →
pay → redeem), but every payment must first pass a **spending policy** —
per-transaction cap, daily budget, destination allowlist. A denied payment
is never signed, so a prompt-injected or buggy agent cannot drain the
wallet. The seller releases content only after verifying the payment
on-chain through Horizon: amount, destination, and invoice memo.

Built for **Stellar Hacks: Full Orbit** (Dec 2026). Runs on Stellar
**testnet** end to end, no real funds involved.

## Who it is for

- **Agent builders** who want their agent to buy data, compute, or API calls
  autonomously without handing it an unlimited wallet.
- **API sellers** who want per-call payment without accounts, API keys, or
  card rails — an invoice is just an amount, a destination, and a memo.

## How it works

```
agent ──GET /items/dataset──────────────▶ seller API
      ◀──402 {amount, destination, memo}──
agent checks SpendingPolicy locally
      ├─ denied  → nothing is signed, nothing hits the network
      └─ allowed → Stellar payment (native XLM, memo = invoice id)
agent ──POST /items/dataset/redeem {invoice_id, tx_hash}──▶ seller
seller verifies tx on Horizon (successful, memo, destination, amount)
      ◀──200 {content, receipt}──
```

Components (all in `tillguard/`):

| File | Role |
| --- | --- |
| `policy.py` | `SpendingPolicy`: per-tx cap, daily cap, allowlist, spend ledger |
| `agent.py` | `GuardedAgent`: invoice → policy check → pay → redeem |
| `server.py` | Paywalled API (stdlib HTTP): 402 invoices, Horizon-verified redeem |
| `stellar_ops.py` | Friendbot funding, payments, receipt verification |

## How to run

Requires Python 3.11+. No secrets, no API keys, testnet only.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python demo.py
```

The demo creates two fresh testnet accounts, funds them with friendbot,
starts the seller API locally, and lets the guarded agent shop under a
policy of 2 XLM per transaction / 3 XLM per day / seller allowlisted:

```
[PAID ] market-brief 0.5 XLM — within policy
[PAID ] dataset      1.8 XLM — within policy
[BLOCK] deep-report  5 XLM — exceeds per-transaction cap 2 XLM
[BLOCK] dataset      1.8 XLM — daily budget exceeded: 2.3 + 1.8 > 3 XLM
[BLOCK] stranger     1 XLM — destination not on allowlist
```

Tests (offline, no network):

```bash
.venv/bin/python -m unittest discover -s tests -v
```

## Proof it runs on Stellar (testnet)

From the demo run on 18 Dec 2026 (`demo-result.json`):

- Seller: `GAX5VSB5B4TGRSI72ORBX46NFH7IJBVX3VEPU5UN563LNT6DATQSXHHI`
- Agent: `GCYCNFBD32N6LBUCSBHAL4W5J2AWYUSYUZ7NERV444KVCSLNJKG3Q24E`
- 0.5 XLM market-brief — tx
  [`907f1d1a…ecc81`](https://stellar.expert/explorer/testnet/tx/907f1d1ad06bf09f01012d712f39c812edb43a14530cf4f3ee72c50eb91ecc81)
  (ledger 6306718, memo `TG:721e7e7a`)
- 1.8 XLM dataset — tx
  [`fe37d905…680d1`](https://stellar.expert/explorer/testnet/tx/fe37d905f3080b09680e4fab1fe5b026fdd344e41bf25e1a7f8684c7783680d1)
  (ledger 6306719, memo `TG:752c67da`)

Re-running `demo.py` creates fresh accounts and fresh transactions.

## Honest limits

- Native XLM only for now; stablecoin (USDC) payments are the obvious next
  asset, the invoice format already carries amount + destination + memo.
- The policy is enforced in the agent process before signing. It stops a
  misbehaving *agent*; it does not stop someone who extracts the raw key.
  The roadmap is a Soroban policy account / delegated signer so the cap is
  enforced on-chain.
- Invoices and the spend ledger are in-memory in this demo; a production
  seller would persist them.
- Catalog content is sample payload, labelled as such.

## Roadmap

1. USDC invoices + path payments (pay in any asset, seller receives USDC).
2. Soroban policy account: caps and allowlist enforced by contract.
3. MPP/x402 facilitator compatibility so existing paid APIs plug in.
4. Persistent ledger + budget alerts for the human owner.

## Licence

MIT — see `LICENSE`.

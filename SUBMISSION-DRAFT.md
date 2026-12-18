# DoraHacks submission draft — Stellar Hacks: Full Orbit

Deadline: 29 Dec 2026 20:00 UTC = **30 Dec 2026 03:00 WIB**.
Submit is clicked by Rizal from his own DoraHacks account.

## Project name

TillGuard — policy-guarded agent payments on Stellar

## Tagline

AI agents got wallets. TillGuard gives them a spending limit.

## Description (paste-ready)

In 2026 agents got wallets and x402/MPP payments went live on Stellar.
What agents did not get is a spending limit: hand an agent a funded key
and a prompt injection, a buggy loop, or one bad price quote can drain it.

TillGuard is a working payment layer for AI agents on Stellar. The agent
buys API access in the x402 style — HTTP 402 invoice, pay on Stellar,
redeem with the tx hash — but every payment must first pass a spending
policy: per-transaction cap, daily budget, and a destination allowlist.
A denied payment is never signed, so nothing reaches the network. The
seller releases content only after verifying the payment on Horizon:
successful transaction, invoice memo, destination, and amount.

The demo runs end to end on Stellar testnet with one command
(`python demo.py`): it creates and funds fresh seller/agent accounts via
friendbot, starts the paywalled API, and lets the guarded agent shop
under a 2 XLM per-transaction / 3 XLM daily policy. Two purchases settle
on-chain; a 5 XLM report, a budget-busting repeat purchase, and a payment
to a non-allowlisted stranger are all blocked before signing.

Proof on testnet (18 Dec 2026 run, see `demo-result.json` in the repo):
- 0.5 XLM — tx 907f1d1ad06bf09f01012d712f39c812edb43a14530cf4f3ee72c50eb91ecc81
- 1.8 XLM — tx fe37d905f3080b09680e4fab1fe5b026fdd344e41bf25e1a7f8684c7783680d1
- Seller GAX5VSB5B4TGRSI72ORBX46NFH7IJBVX3VEPU5UN563LNT6DATQSXHHI
- Agent GCYCNFBD32N6LBUCSBHAL4W5J2AWYUSYUZ7NERV444KVCSLNJKG3Q24E

Honest limits: native XLM only today (USDC invoices next), policy is
enforced in the agent process before signing (roadmap: Soroban policy
account so caps are enforced on-chain), invoices/ledger are in-memory in
the demo, catalog content is labelled sample payload.

## Tech stack

Python 3.12, stellar-sdk, Horizon testnet API, friendbot. No secrets or
API keys needed to run; 12 offline unit tests.

## Links to fill at submit time

- GitHub repo: <push ~/workspace/stellar-hacks to a public repo first —
  suggested name `tillguard` under agent66-builder or Rizal's account>
- Demo video: optional, script below.

## Demo video script (60–90 seconds)

1. (0–10s) "In 2026, agents got wallets. Nobody gave them a spending
   limit." Show README title.
2. (10–25s) Run `python demo.py`. Point at friendbot funding and the
   policy line: 2 XLM per transaction, 3 per day, seller allowlisted.
3. (25–45s) Two PAID lines appear. Open one tx hash on stellar.expert
   testnet: amount, memo `TG:…`, successful.
4. (45–70s) Three BLOCK lines: 5 XLM report over the per-tx cap, repeat
   purchase over the daily budget, stranger not on the allowlist.
   "Denied means never signed. Nothing hit the network."
5. (70–90s) Seller balance up exactly 2.3 XLM. "TillGuard: agents can
   pay. They just can't overspend. Roadmap: USDC invoices and a Soroban
   policy account."

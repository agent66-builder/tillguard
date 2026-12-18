#!/usr/bin/env python3
"""TillGuard end-to-end demo on Stellar testnet.

One command:  python demo.py

Creates two fresh testnet accounts (seller + agent), funds them with
friendbot, starts the paywalled API locally, then lets the guarded agent
shop. Two purchases settle on-chain; three are blocked by policy before
anything is signed. Every settled payment prints its testnet tx hash.
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from stellar_sdk import Server

from tillguard.agent import GuardedAgent
from tillguard.policy import SpendingPolicy
from tillguard.server import Shop, serve
from tillguard.stellar_ops import (
    HORIZON_TESTNET,
    balance_xlm,
    fund_with_friendbot,
    new_keypair,
)

EXPLORER = "https://stellar.expert/explorer/testnet/tx/"


def main() -> None:
    horizon = Server(HORIZON_TESTNET)
    seller = new_keypair()
    agent_key = new_keypair()
    print("Funding fresh testnet accounts via friendbot…")
    fund_with_friendbot(seller.public_key)
    fund_with_friendbot(agent_key.public_key)
    print(f"  seller  {seller.public_key}")
    print(f"  agent   {agent_key.public_key}")
    print(f"  agent balance {balance_xlm(horizon, agent_key.public_key)} XLM (testnet)")

    shop = Shop(seller.public_key, horizon)
    httpd = serve(shop)
    base = f"http://127.0.0.1:{httpd.server_address[1]}"

    policy = SpendingPolicy(
        per_tx_cap=Decimal("2"),
        daily_cap=Decimal("3"),
        allowlist={seller.public_key},
    )
    agent = GuardedAgent(agent_key, policy, horizon)
    print("\nPolicy: per-tx cap 2 XLM · daily cap 3 XLM · seller allowlisted\n")

    results = []
    for item in ["market-brief", "dataset", "deep-report", "dataset"]:
        report = agent.buy(base, item)
        results.append(report)
        mark = "PAID " if report["tx_hash"] else "BLOCK"
        print(f"[{mark}] {item:<12} {report['amount_xlm']} XLM — {report['policy']['reason']}")
        if report["tx_hash"]:
            print(f"        tx {report['tx_hash']}")
            print(f"        {EXPLORER}{report['tx_hash']}")
            print(f"        content: {report['content'][:70]}…")

    # A prompt-injected instruction to pay a stranger: blocked by allowlist.
    stranger = new_keypair().public_key
    decision = policy.check(Decimal("1"), stranger)
    print(f"[BLOCK] stranger     1 XLM — {decision.reason}")

    print(f"\nSpent today: {policy.spent_today()} / {policy.daily_cap} XLM")
    print(f"Seller balance now {balance_xlm(horizon, seller.public_key)} XLM (testnet)")

    out = Path(__file__).with_name("demo-result.json")
    out.write_text(json.dumps(
        {
            "network": "stellar-testnet",
            "seller": seller.public_key,
            "agent": agent_key.public_key,
            "purchases": results,
        },
        indent=2,
    ))
    print(f"\nWrote {out.name} (public keys + tx hashes only, no secrets)")
    httpd.shutdown()


if __name__ == "__main__":
    main()

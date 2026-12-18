"""The buyer side: an AI agent that pays for API access, under policy."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from decimal import Decimal

from stellar_sdk import Keypair, Server

from .policy import SpendingPolicy
from .stellar_ops import HORIZON_TESTNET, pay


class GuardedAgent:
    """Holds a Stellar key, but can only spend inside its SpendingPolicy."""

    def __init__(
        self,
        keypair: Keypair,
        policy: SpendingPolicy,
        horizon: Server | None = None,
    ):
        self.keypair = keypair
        self.policy = policy
        self.horizon = horizon or Server(HORIZON_TESTNET)

    @property
    def public_key(self) -> str:
        return self.keypair.public_key

    def buy(self, base_url: str, item: str) -> dict:
        """Request an invoice, check policy, pay, redeem. Returns a report."""
        invoice = self._request_invoice(base_url, item)
        amount = Decimal(invoice["amount_xlm"])
        decision = self.policy.check(amount, invoice["destination"])
        report = {
            "item": item,
            "amount_xlm": str(amount),
            "destination": invoice["destination"],
            "policy": {"allowed": decision.allowed, "reason": decision.reason},
            "tx_hash": None,
            "content": None,
        }
        if not decision.allowed:
            return report  # blocked before signing: nothing hits the network

        tx_hash = pay(
            self.horizon,
            self.keypair,
            invoice["destination"],
            amount,
            invoice["memo"],
        )
        self.policy.record(amount, invoice["destination"], tx_hash=tx_hash)
        report["tx_hash"] = tx_hash
        redeemed = self._redeem(base_url, item, invoice["invoice_id"], tx_hash)
        report["content"] = redeemed.get("content")
        report["receipt"] = redeemed.get("receipt")
        return report

    @staticmethod
    def _request_invoice(base_url: str, item: str) -> dict:
        try:
            with urllib.request.urlopen(f"{base_url}/items/{item}", timeout=15) as r:
                raise RuntimeError(f"expected 402, got {r.status}")
        except urllib.error.HTTPError as e:
            if e.code != 402:
                raise
            return json.loads(e.read().decode())["payment_required"]

    @staticmethod
    def _redeem(base_url: str, item: str, invoice_id: str, tx_hash: str) -> dict:
        body = json.dumps({"invoice_id": invoice_id, "tx_hash": tx_hash}).encode()
        req = urllib.request.Request(
            f"{base_url}/items/{item}/redeem",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())

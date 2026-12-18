"""Spending policy for an AI agent wallet.

The policy is checked *before* anything is signed. A denied payment never
reaches the network, so a prompt-injected or buggy agent cannot drain the
wallet even though it holds the key.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


@dataclass
class SpendRecord:
    amount: Decimal
    destination: str
    at: datetime
    tx_hash: str | None = None


@dataclass
class SpendingPolicy:
    """Guardrails for one agent wallet. All amounts in XLM."""

    per_tx_cap: Decimal
    daily_cap: Decimal
    allowlist: set[str] = field(default_factory=set)  # empty = allow any
    history: list[SpendRecord] = field(default_factory=list)

    def spent_today(self, now: datetime | None = None) -> Decimal:
        now = now or datetime.now(timezone.utc)
        return sum(
            (r.amount for r in self.history if r.at.date() == now.date()),
            Decimal("0"),
        )

    def check(
        self,
        amount: Decimal,
        destination: str,
        now: datetime | None = None,
    ) -> Decision:
        if amount <= 0:
            return Decision(False, "amount must be positive")
        if self.allowlist and destination not in self.allowlist:
            return Decision(False, f"destination {destination[:8]}… not on allowlist")
        if amount > self.per_tx_cap:
            return Decision(
                False,
                f"{amount} XLM exceeds per-transaction cap {self.per_tx_cap} XLM",
            )
        spent = self.spent_today(now)
        if spent + amount > self.daily_cap:
            return Decision(
                False,
                f"daily budget exceeded: {spent} + {amount} > {self.daily_cap} XLM",
            )
        return Decision(True, "within policy")

    def record(
        self,
        amount: Decimal,
        destination: str,
        tx_hash: str | None = None,
        now: datetime | None = None,
    ) -> SpendRecord:
        rec = SpendRecord(
            amount=amount,
            destination=destination,
            at=now or datetime.now(timezone.utc),
            tx_hash=tx_hash,
        )
        self.history.append(rec)
        return rec

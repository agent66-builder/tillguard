import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from tillguard.policy import SpendingPolicy
from tillguard.server import Shop
from tillguard.stellar_ops import match_payment_op

SELLER = "G" + "A" * 55
STRANGER = "G" + "B" * 55


def policy() -> SpendingPolicy:
    return SpendingPolicy(
        per_tx_cap=Decimal("2"),
        daily_cap=Decimal("3"),
        allowlist={SELLER},
    )


class PolicyTests(unittest.TestCase):
    def test_allows_within_caps(self):
        self.assertTrue(policy().check(Decimal("0.5"), SELLER).allowed)

    def test_blocks_over_per_tx_cap(self):
        d = policy().check(Decimal("5"), SELLER)
        self.assertFalse(d.allowed)
        self.assertIn("per-transaction cap", d.reason)

    def test_blocks_non_allowlisted_destination(self):
        d = policy().check(Decimal("1"), STRANGER)
        self.assertFalse(d.allowed)
        self.assertIn("allowlist", d.reason)

    def test_daily_cap_counts_todays_spend_only(self):
        p = policy()
        now = datetime.now(timezone.utc)
        p.record(Decimal("1.8"), SELLER, now=now)
        p.record(Decimal("1.8"), SELLER, now=now - timedelta(days=1))
        self.assertEqual(p.spent_today(now), Decimal("1.8"))
        self.assertFalse(p.check(Decimal("1.8"), SELLER, now=now).allowed)
        self.assertTrue(p.check(Decimal("1.2"), SELLER, now=now).allowed)

    def test_blocks_non_positive(self):
        self.assertFalse(policy().check(Decimal("0"), SELLER).allowed)


class ReceiptTests(unittest.TestCase):
    def op(self, to=SELLER, amount="0.5000000", asset_type="native", type_="payment"):
        return {"type": type_, "asset_type": asset_type, "to": to, "amount": amount}

    def test_matches_exact_payment(self):
        ok, _ = match_payment_op([self.op()], SELLER, Decimal("0.5"))
        self.assertTrue(ok)

    def test_rejects_underpayment(self):
        ok, why = match_payment_op([self.op(amount="0.4")], SELLER, Decimal("0.5"))
        self.assertFalse(ok)
        self.assertIn("underpaid", why)

    def test_rejects_wrong_destination(self):
        ok, _ = match_payment_op([self.op(to=STRANGER)], SELLER, Decimal("0.5"))
        self.assertFalse(ok)

    def test_ignores_non_native_ops(self):
        ok, _ = match_payment_op(
            [self.op(asset_type="credit_alphanum4")], SELLER, Decimal("0.5")
        )
        self.assertFalse(ok)


class ShopTests(unittest.TestCase):
    def test_invoice_shape_and_memo_limit(self):
        shop = Shop(SELLER, horizon=object())
        inv = shop.invoice_for("market-brief")
        self.assertEqual(inv["amount_xlm"], "0.5")
        self.assertEqual(inv["destination"], SELLER)
        self.assertLessEqual(len(inv["memo"].encode()), 28)

    def test_unknown_item(self):
        shop = Shop(SELLER, horizon=object())
        self.assertIsNone(shop.invoice_for("nope"))

    def test_redeem_unknown_invoice(self):
        shop = Shop(SELLER, horizon=object())
        code, _ = shop.redeem("market-brief", "deadbeef", "abc")
        self.assertEqual(code, 404)


if __name__ == "__main__":
    unittest.main()

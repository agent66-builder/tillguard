"""Stellar testnet operations: accounts, payments, receipt verification."""

from __future__ import annotations

import json
import urllib.request
from decimal import Decimal

from stellar_sdk import Asset, Keypair, Network, Server, TransactionBuilder

HORIZON_TESTNET = "https://horizon-testnet.stellar.org"
FRIENDBOT = "https://friendbot.stellar.org"
PASSPHRASE = Network.TESTNET_NETWORK_PASSPHRASE


def new_keypair() -> Keypair:
    return Keypair.random()


def fund_with_friendbot(public_key: str) -> dict:
    """Fund a fresh testnet account with free test XLM."""
    url = f"{FRIENDBOT}?addr={public_key}"
    req = urllib.request.Request(url, headers={"User-Agent": "tillguard-demo/0.1"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def balance_xlm(server: Server, public_key: str) -> Decimal:
    account = server.accounts().account_id(public_key).call()
    for bal in account["balances"]:
        if bal["asset_type"] == "native":
            return Decimal(bal["balance"])
    return Decimal("0")


def pay(
    server: Server,
    source: Keypair,
    destination: str,
    amount_xlm: Decimal,
    memo: str,
) -> str:
    """Send a native XLM payment with a text memo. Returns the tx hash."""
    if len(memo.encode()) > 28:
        raise ValueError("text memo exceeds 28 bytes")
    source_account = server.load_account(source.public_key)
    tx = (
        TransactionBuilder(
            source_account=source_account,
            network_passphrase=PASSPHRASE,
            base_fee=100,
        )
        .append_payment_op(
            destination=destination,
            asset=Asset.native(),
            amount=str(amount_xlm),
        )
        .add_text_memo(memo)
        .set_timeout(60)
        .build()
    )
    tx.sign(source)
    response = server.submit_transaction(tx)
    return response["hash"]


def verify_receipt(
    server: Server,
    tx_hash: str,
    *,
    destination: str,
    amount_xlm: Decimal,
    memo: str,
) -> tuple[bool, str]:
    """Verify on Horizon that tx_hash paid `destination` at least
    `amount_xlm` and carries the expected memo."""
    tx = server.transactions().transaction(tx_hash).call()
    if not tx.get("successful"):
        return False, "transaction not successful"
    if (tx.get("memo") or "") != memo:
        return False, f"memo mismatch: {tx.get('memo')!r} != {memo!r}"
    ops = server.operations().for_transaction(tx_hash).call()
    return match_payment_op(ops["_embedded"]["records"], destination, amount_xlm)


def match_payment_op(
    records: list[dict], destination: str, amount_xlm: Decimal
) -> tuple[bool, str]:
    """Pure matcher over Horizon operation records (unit-testable)."""
    for op in records:
        if op.get("type") != "payment" or op.get("asset_type") != "native":
            continue
        if op.get("to") != destination:
            continue
        if Decimal(op.get("amount", "0")) >= amount_xlm:
            return True, "payment verified"
        return False, f"underpaid: {op.get('amount')} < {amount_xlm}"
    return False, "no matching payment operation"

"""A paywalled API in the x402 style, settled on Stellar testnet.

GET  /items/<name>          -> 402 + invoice (amount, destination, memo)
POST /items/<name>/redeem   -> {invoice_id, tx_hash}; verifies the payment
                               on Horizon and only then releases the content
GET  /health                -> {"ok": true}
"""

from __future__ import annotations

import json
import secrets
import threading
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from stellar_sdk import Server

from .stellar_ops import HORIZON_TESTNET, verify_receipt

CATALOG: dict[str, dict] = {
    "market-brief": {
        "price_xlm": Decimal("0.5"),
        "content": "Market brief: XLM payment volume on Stellar is compounding; "
        "agent wallets are the new distribution channel.",
    },
    "dataset": {
        "price_xlm": Decimal("1.8"),
        "content": "Dataset: 90 days of Stellar DEX payment corridors, cleaned "
        "and labelled (sample payload for the demo).",
    },
    "deep-report": {
        "price_xlm": Decimal("5"),
        "content": "Deep report: full-orbit review of Stellar's 2026 upgrades.",
    },
}


class Shop:
    def __init__(self, seller_public_key: str, horizon: Server | None = None):
        self.seller = seller_public_key
        self.horizon = horizon or Server(HORIZON_TESTNET)
        self.invoices: dict[str, dict] = {}
        self.lock = threading.Lock()

    def invoice_for(self, item: str) -> dict | None:
        entry = CATALOG.get(item)
        if entry is None:
            return None
        invoice_id = secrets.token_hex(4)
        invoice = {
            "invoice_id": invoice_id,
            "item": item,
            "amount_xlm": str(entry["price_xlm"]),
            "destination": self.seller,
            "memo": f"TG:{invoice_id}",
            "paid": False,
        }
        with self.lock:
            self.invoices[invoice_id] = invoice
        return invoice

    def redeem(self, item: str, invoice_id: str, tx_hash: str) -> tuple[int, dict]:
        with self.lock:
            invoice = self.invoices.get(invoice_id)
        if invoice is None or invoice["item"] != item:
            return 404, {"error": "unknown invoice"}
        if invoice["paid"]:
            return 409, {"error": "invoice already redeemed"}
        ok, why = verify_receipt(
            self.horizon,
            tx_hash,
            destination=invoice["destination"],
            amount_xlm=Decimal(invoice["amount_xlm"]),
            memo=invoice["memo"],
        )
        if not ok:
            return 402, {"error": f"payment not verified: {why}"}
        with self.lock:
            invoice["paid"] = True
        return 200, {
            "item": item,
            "content": CATALOG[item]["content"],
            "receipt": {"tx_hash": tx_hash, "verified": why},
        }


def make_handler(shop: Shop):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # keep demo output clean
            pass

        def _send(self, code: int, payload: dict):
            body = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/health":
                return self._send(200, {"ok": True})
            if self.path.startswith("/items/"):
                item = self.path[len("/items/"):]
                invoice = shop.invoice_for(item)
                if invoice is None:
                    return self._send(404, {"error": "unknown item"})
                return self._send(402, {"payment_required": invoice})
            return self._send(404, {"error": "not found"})

        def do_POST(self):
            parts = self.path.strip("/").split("/")
            if len(parts) == 3 and parts[0] == "items" and parts[2] == "redeem":
                length = int(self.headers.get("Content-Length") or 0)
                try:
                    data = json.loads(self.rfile.read(length) or b"{}")
                except json.JSONDecodeError:
                    return self._send(400, {"error": "invalid json"})
                code, payload = shop.redeem(
                    parts[1], data.get("invoice_id", ""), data.get("tx_hash", "")
                )
                return self._send(code, payload)
            return self._send(404, {"error": "not found"})

    return Handler


def serve(shop: Shop, port: int = 0) -> ThreadingHTTPServer:
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(shop))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd

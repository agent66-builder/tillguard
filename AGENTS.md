# Running TillGuard (for judges and agents)

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python demo.py          # end-to-end demo on Stellar testnet
.venv/bin/python -m unittest discover -s tests -v   # offline tests
```

- Network: Stellar **testnet** only (`https://horizon-testnet.stellar.org`).
- No environment variables, no secrets, no API keys. The demo generates
  fresh keypairs and funds them via friendbot; secrets never leave memory.
- Expected demo result: 2 PAID purchases with testnet tx hashes, then
  3 BLOCKED attempts (per-tx cap, daily cap, allowlist).

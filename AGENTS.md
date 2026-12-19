# AGENTS.md — run instructions for judges / agents

One command starts the demo (Stellar testnet, ephemeral keys, no secrets):

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python orbit_escrow.py demo --amount 25
```

Expected: 5 successful testnet transactions printed with hashes,
`demo-result.json` written, worker balance delta exactly +25.0 XLM.
Offline tests: `.venv/bin/python -m pytest tests/ -q` (7 tests, no network).
No environment variables required. Never point this at mainnet with real
funds without a security review; demo keys are generated in memory only.

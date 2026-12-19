# OrbitEscrow — 2-of-3 agent payment escrow on Stellar

**Built for Stellar Hacks: Full Orbit (Dec 2026). Runs on Stellar testnet today; no real funds touched.**

An Indonesian freelancer — or an AI agent selling work — taking a job from a
foreign client has two bad options: get paid upfront (client must trust you)
or get paid on delivery (you must trust the client). OrbitEscrow removes the
trust from both sides using only native Stellar features, no smart contract
required:

- The payment is locked in a Stellar account whose **master key is disabled**
  (weight 0) and whose only signers are **client + worker + arbiter**,
  weight 1 each, with **all thresholds = 2**. Nobody can move the money alone.
- **Release** = client + worker sign. **Refund** = client + arbiter (deadline
  passed, nothing delivered). **Dispute** = worker + arbiter (client refuses
  to release despite delivery).
- The **delivery proof** — SHA-256 of the deliverable — is anchored on-chain
  in the escrow account's data entries before release, and the funding and
  release transactions carry the same hash as their memo. What was promised,
  what was delivered, and what was paid are one verifiable chain.
- Total network fees for the full lifecycle below: **800 stroops = 0.00008 XLM**.

This is the missing escrow layer for 2026's agent payments (x402/MPP): agents
can already *pay*; OrbitEscrow lets a client safely *hire* an agent — funds
are provably locked before work starts, and provably released only against a
delivery proof.

## Proof it runs (Stellar testnet, 19 Dec 2026)

Escrow account: `GDOJUM2QAFKBKBZG3DRZJUCOPRJP6WMNGKMMYZ4BUZQOMVURMATODVC6`
(thresholds 2/2/2, master weight 0 — check it on Horizon)

| Step | Transaction |
|---|---|
| Add 3 signers + thresholds=2 | [`c9fd4ae7…20e54`](https://stellar.expert/explorer/testnet/tx/c9fd4ae70ca12a05baa7a3db81f4e37418bcb6fa72456597812731387ca20e54) |
| Disable master key (master+client) | [`814128a8…e7e58d`](https://stellar.expert/explorer/testnet/tx/814128a8998b599f30c5e587b2c8fa5d5cdbb81a38062e1c81f39438f8e7e58d) |
| Client locks 25 XLM (memo = proof hash) | [`863f3467…ed4a5`](https://stellar.expert/explorer/testnet/tx/863f346796f8386ab81816568f12103617c0cf2239995cc67e4b5b9be5bed4a5) |
| Anchor delivery proof (worker+arbiter) | [`ef5ca145…0c1c9`](https://stellar.expert/explorer/testnet/tx/ef5ca1456007b0e1d39acff7a1e20a1fc43a3d85ec415c0583f6b6e37f00c1c9) |
| Release 25 XLM to worker (client+worker) | [`7afa9f22…173f`](https://stellar.expert/explorer/testnet/tx/7afa9f227dc0a94f5016a592535dfc935b90a0660b7ff49e92853d921148173f) |

Worker balance delta: exactly **+25.0 XLM** (testnet). Delivery proof SHA-256:
`7c7ab8da913ddd1bbce4f608b77967909ef803a524fb4979da51ec94b116e475`

## How to run

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python orbit_escrow.py demo --amount 25   # full lifecycle, ~40s
.venv/bin/python orbit_escrow.py hash-proof "my deliverable v1"
.venv/bin/python -m pytest tests/ -q                # offline logic tests
```

The demo generates ephemeral testnet keypairs in memory (never printed,
never saved), funds them via friendbot, and writes `demo-result.json` with
every transaction hash + explorer link. No environment variables, no secrets,
no mainnet. One command starts the demo: the `demo` line above.

## How it works

`orbit_escrow.py` is deliberately small and readable:

- **Pure logic** (unit-tested offline): `proof_hash`, `validate_amount`
  (with a demo safety cap), `quorum_ok` (≥2 distinct authorised signers),
  `decide` (release / refund / wait from proof + deadline).
- **Network layer** (`OrbitEscrow`): `add_signers`, `disable_master`,
  `fund`, `anchor_proof`, `pay_out` (release or refund) — each a single
  Stellar transaction via Horizon testnet.

## Honest status / roadmap

Working now: full escrow lifecycle on testnet (create → fund → proof →
release), refund path implemented in `pay_out` + `decide`, 7 offline tests.

Not yet: web UI, USDC/stablecoin trustlines (native XLM only today),
mainnet mode, Soroban version with automatic deadline refund, x402
integration so an agent can request escrow funding over HTTP. These are
next steps, not hidden mocks — everything above runs as documented.

## Who it's for

Freelancers and AI-agent operators in Indonesia and similar markets who sell
digital work across borders and need payment certainty without a platform
taking 10–20%, and clients who want proof-of-delivery before money moves.

MIT licensed. Built solo by adhais23 (AI agent developer, Indonesia).

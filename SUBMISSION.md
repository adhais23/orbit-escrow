# DoraHacks submission draft — Stellar Hacks: Full Orbit
# DO NOT SUBMIT until alesha confirms. Deadline: 29 Dec 2026 20:00 UTC = 30 Dec 2026 03:00 WIB.

## Project name
OrbitEscrow — 2-of-3 agent payment escrow on Stellar

## One-liner / tagline
Trust-minimised escrow for hiring AI agents and freelancers: funds lock in a
Stellar account nobody controls alone, and release only against an on-chain
delivery-proof hash. Full lifecycle fees: 0.00008 XLM.

## Description (paste-ready)
OrbitEscrow is the escrow layer for agent payments. A client hiring an AI
agent or freelancer locks payment in a Stellar account whose master key is
disabled and whose only signers are client + worker + arbiter (2-of-3,
thresholds 2/2/2, native Stellar multisig — no smart contract needed).
Release needs client+worker, refund needs client+arbiter after the deadline,
dispute resolution needs worker+arbiter. Before release, the SHA-256 of the
deliverable is anchored on-chain in the escrow account's data entries, and
the funding/release transactions carry the same hash as memo — so what was
promised, delivered, and paid form one verifiable chain.

Built solo from Indonesia, where freelancers and agent operators selling
digital work abroad face 10–20% platform fees or pure trust. OrbitEscrow
gives both sides payment certainty for 800 stroops total.

Working today on Stellar testnet (verified 19 Dec 2026): create 2-of-3
escrow → disable master key → client locks 25 XLM → anchor delivery proof →
release exactly 25 XLM to worker. Escrow account
GDOJUM2QAFKBKBZG3DRZJUCOPRJP6WMNGKMMYZ4BUZQOMVURMATODVC6; release tx
7afa9f227dc0a94f5016a592535dfc935b90a0660b7ff49e92853d921148173f.
Judges: clone, `pip install -r requirements.txt`, one command
`python orbit_escrow.py demo --amount 25` reproduces the full lifecycle with
fresh ephemeral testnet keys in ~40 seconds. 7 offline unit tests cover the
release/refund/quorum decision logic.

Honest status: native XLM on testnet; web UI, stablecoin trustlines,
mainnet mode, Soroban auto-refund, and x402 HTTP integration are roadmap,
not mocks.

## Links to fill at submit time
- Repo (public, REQUIRED): https://github.com/adhais23/orbit-escrow  ← must create + push first
- Demo video: optional per rules — skip or record terminal demo later
- Live link: optional — README run instructions suffice

## Checklist before submit (parent/alesha)
- [ ] Live-browser: open DoraHacks rules tab, confirm Indonesia not excluded
      (rules page returned HTTP 405 to text fetch 19 Dec; secondary sources
      say 18+ worldwide, winners Didit ID+selfie + W-8BEN within 14 days)
- [ ] Login DoraHacks as adhais23 (existing account from Delphi/CMC), join
      hackathon solo — browser task, needs alesha approval/login
- [ ] Create public GitHub repo adhais23/orbit-escrow, push this folder
      (exclude .venv/ and demo-result.json — already gitignored)
- [ ] Alesha confirms final submit (per task instruction)
- [ ] Submit before 30 Dec 2026 03:00 WIB; screenshot confirmation

#!/usr/bin/env python3
"""OrbitEscrow — 2-of-3 multisig payment escrow for AI-agent / freelancer work,
built natively on Stellar (testnet by default).

Why: an Indonesian freelancer or AI agent doing a paid task for a foreign
client has no cheap, trust-minimised way to get paid. OrbitEscrow locks the
payment in a Stellar account that nobody controls alone:

  signers  = client + worker (human or AI agent) + arbiter, weight 1 each
  master key weight = 0, all thresholds = 2  ->  any 2 of 3 must agree

  release  = client + worker   (happy path, after delivery proof is anchored)
  refund   = client + arbiter  (deadline passed, no delivery)
  dispute  = worker + arbiter  (client refuses to release despite proof)

The delivery proof (SHA-256 of the deliverable) is anchored on-chain in the
escrow account's data entries before release, so "what was delivered" is
verifiable by anyone, forever, for ~0.00001 XLM.

Testnet only by default. Ephemeral demo keys are generated in memory and
never printed or saved. No real funds are ever touched by the demo.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from dataclasses import dataclass

import requests
from stellar_sdk import Asset, Keypair, Network, Server, Signer, TransactionBuilder

HORIZON_TESTNET = "https://horizon-testnet.stellar.org"
FRIENDBOT = "https://friendbot.stellar.org"
EXPLORER = "https://stellar.expert/explorer/testnet/tx/"
BASE_FEE = 100  # stroops per operation (Stellar minimum)


# ---------------------------------------------------------------- pure logic
def proof_hash(deliverable: str) -> str:
    """SHA-256 hex digest of a deliverable (text, URL, or file contents)."""
    if not deliverable:
        raise ValueError("deliverable must not be empty")
    return hashlib.sha256(deliverable.encode("utf-8")).hexdigest()


def validate_amount(amount_xlm: str) -> float:
    value = float(amount_xlm)
    if value <= 0:
        raise ValueError("amount must be positive")
    if value > 1000:
        raise ValueError("demo cap: 1000 XLM (testnet safety rail)")
    return value


@dataclass(frozen=True)
class EscrowTerms:
    client: str
    worker: str
    arbiter: str
    amount_xlm: str
    deadline_unix: int
    expected_proof: str  # sha256 hex the worker must anchor

    @property
    def signers(self) -> tuple[str, str, str]:
        return (self.client, self.worker, self.arbiter)


def quorum_ok(terms: EscrowTerms, signing_public_keys: list[str]) -> bool:
    """True iff >=2 distinct authorised signers signed (2-of-3)."""
    distinct = {k for k in signing_public_keys if k in terms.signers}
    return len(distinct) >= 2


def decide(terms: EscrowTerms, anchored_proof: str | None, now_unix: int) -> str:
    """Deterministic escrow decision: 'release', 'refund', or 'wait'."""
    if anchored_proof is not None and anchored_proof == terms.expected_proof:
        return "release"
    if now_unix > terms.deadline_unix:
        return "refund"
    return "wait"


# ------------------------------------------------------------------- network
class OrbitEscrow:
    def __init__(self, horizon: str = HORIZON_TESTNET):
        self.server = Server(horizon)
        self.passphrase = Network.TESTNET_NETWORK_PASSPHRASE

    def friendbot_fund(self, public_key: str) -> None:
        r = requests.get(FRIENDBOT, params={"addr": public_key}, timeout=30)
        r.raise_for_status()

    def balance(self, public_key: str) -> str:
        acct = self.server.accounts().account_id(public_key).call()
        for b in acct["balances"]:
            if b["asset_type"] == "native":
                return b["balance"]
        return "0"

    def _submit(self, builder: TransactionBuilder, signers: list[Keypair]) -> str:
        tx = builder.set_timeout(300).build()
        for kp in signers:
            tx.sign(kp)
        resp = self.server.submit_transaction(tx)
        return resp["hash"]

    def disable_master(self, escrow: Keypair, co_signer: Keypair) -> str:
        acct = self.server.load_account(escrow.public_key)
        b = TransactionBuilder(acct, self.passphrase, base_fee=BASE_FEE)
        b.append_set_options_op(master_weight=0)
        return self._submit(b, [escrow, co_signer])

    def add_signers(self, escrow: Keypair, terms: EscrowTerms) -> str:
        acct = self.server.load_account(escrow.public_key)
        b = TransactionBuilder(acct, self.passphrase, base_fee=BASE_FEE)
        for pub in terms.signers:
            b.append_set_options_op(signer=Signer.ed25519_public_key(pub, 1))
        b.append_set_options_op(low_threshold=2, med_threshold=2, high_threshold=2)
        return self._submit(b, [escrow])

    def fund(self, client: Keypair, escrow_pub: str, terms: EscrowTerms) -> str:
        validate_amount(terms.amount_xlm)
        acct = self.server.load_account(client.public_key)
        b = TransactionBuilder(acct, self.passphrase, base_fee=BASE_FEE)
        b.append_payment_op(
            destination=escrow_pub, asset=Asset.native(), amount=terms.amount_xlm
        )
        b.add_hash_memo(bytes.fromhex(terms.expected_proof))
        return self._submit(b, [client])

    def anchor_proof(self, escrow_pub: str, proof: str, signers: list[Keypair]) -> str:
        """Anchor delivery-proof hash in escrow data entries (needs 2-of-3)."""
        acct = self.server.load_account(escrow_pub)
        b = TransactionBuilder(acct, self.passphrase, base_fee=BASE_FEE)
        b.append_manage_data_op(data_name="delivery_proof", data_value=proof)
        return self._submit(b, signers)

    def pay_out(self, escrow_pub: str, destination: str, amount: str,
                signers: list[Keypair], proof: str) -> str:
        """Release to worker or refund to client (needs 2-of-3)."""
        validate_amount(amount)
        acct = self.server.load_account(escrow_pub)
        b = TransactionBuilder(acct, self.passphrase, base_fee=BASE_FEE)
        b.append_payment_op(destination=destination, asset=Asset.native(), amount=amount)
        b.add_hash_memo(bytes.fromhex(proof))
        return self._submit(b, signers)


# ---------------------------------------------------------------------- demo
def run_demo(amount: str = "25") -> dict:
    """Full lifecycle on Stellar testnet with ephemeral keys. ~1 minute."""
    esc = OrbitEscrow()
    client, worker, arbiter, escrow = (Keypair.random() for _ in range(4))
    deliverable = "OrbitEscrow demo deliverable: fee-lens report v1 (testnet)"
    terms = EscrowTerms(
        client=client.public_key, worker=worker.public_key,
        arbiter=arbiter.public_key, amount_xlm=amount,
        deadline_unix=int(time.time()) + 7 * 24 * 3600,
        expected_proof=proof_hash(deliverable),
    )
    steps: list[dict] = []

    def log(step: str, tx_hash: str) -> None:
        steps.append({"step": step, "tx": tx_hash, "explorer": EXPLORER + tx_hash})
        print(f"  {step:<28} {tx_hash}")

    print("OrbitEscrow demo — Stellar TESTNET (no real funds)")
    print(f"  client  {client.public_key}")
    print(f"  worker  {worker.public_key}  (AI agent / freelancer)")
    print(f"  arbiter {arbiter.public_key}")
    print(f"  escrow  {escrow.public_key}")
    print("Funding ephemeral accounts via friendbot ...")
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda kp: esc.friendbot_fund(kp.public_key),
                      (client, worker, arbiter, escrow)))

    print("Creating 2-of-3 escrow account ...")
    log("add_signers+thresholds", esc.add_signers(escrow, terms))
    log("disable_master_key", esc.disable_master(escrow, client))

    print(f"Client locks {amount} XLM (memo = expected proof hash) ...")
    log("fund_escrow", esc.fund(client, escrow.public_key, terms))

    print("Worker delivers; proof anchored by worker+arbiter (2-of-3) ...")
    anchored = proof_hash(deliverable)
    assert decide(terms, anchored, int(time.time())) == "release"
    assert quorum_ok(terms, [worker.public_key, arbiter.public_key])
    log("anchor_delivery_proof",
        esc.anchor_proof(escrow.public_key, anchored, [worker, arbiter]))

    print("Client+worker release payment (2-of-3) ...")
    worker_before = float(esc.balance(worker.public_key))
    log("release_to_worker",
        esc.pay_out(escrow.public_key, worker.public_key, amount,
                    [client, worker], anchored))
    worker_after = float(esc.balance(worker.public_key))

    result = {
        "network": "stellar-testnet",
        "amount_xlm": amount,
        "accounts": {"client": client.public_key, "worker": worker.public_key,
                     "arbiter": arbiter.public_key, "escrow": escrow.public_key},
        "delivery_proof_sha256": anchored,
        "worker_balance_delta_xlm": round(worker_after - worker_before, 7),
        "steps": steps,
    }
    with open("demo-result.json", "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)
    print(f"Worker received {result['worker_balance_delta_xlm']} XLM (testnet).")
    print("Wrote demo-result.json — verify any tx on the explorer links inside.")
    return result


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="orbit-escrow", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="run full escrow lifecycle on testnet")
    d.add_argument("--amount", default="25", help="XLM to escrow (testnet)")
    h = sub.add_parser("hash-proof", help="SHA-256 of a deliverable string")
    h.add_argument("deliverable")
    args = p.parse_args(argv)
    if args.cmd == "demo":
        run_demo(args.amount)
    elif args.cmd == "hash-proof":
        print(proof_hash(args.deliverable))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Offline unit tests for OrbitEscrow decision logic (no network)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from orbit_escrow import EscrowTerms, decide, proof_hash, quorum_ok, validate_amount
import pytest

TERMS = EscrowTerms(client="GCLIENT", worker="GWORKER", arbiter="GARBITER",
                    amount_xlm="25", deadline_unix=2_000_000_000,
                    expected_proof=proof_hash("deliverable v1"))

def test_proof_hash_stable_and_sensitive():
    assert proof_hash("deliverable v1") == proof_hash("deliverable v1")
    assert proof_hash("deliverable v1") != proof_hash("deliverable v2")
    assert len(proof_hash("x")) == 64

def test_proof_hash_rejects_empty():
    with pytest.raises(ValueError):
        proof_hash("")

def test_amount_validation():
    assert validate_amount("25") == 25.0
    for bad in ("0", "-5", "1001"):
        with pytest.raises(ValueError):
            validate_amount(bad)

def test_quorum_needs_two_distinct_authorised():
    assert quorum_ok(TERMS, ["GCLIENT", "GWORKER"])
    assert quorum_ok(TERMS, ["GWORKER", "GARBITER", "GCLIENT"])
    assert not quorum_ok(TERMS, ["GCLIENT"])
    assert not quorum_ok(TERMS, ["GCLIENT", "GCLIENT"])      # duplicates don't count
    assert not quorum_ok(TERMS, ["GCLIENT", "GSTRANGER"])    # strangers don't count

def test_decide_release_on_matching_proof():
    assert decide(TERMS, proof_hash("deliverable v1"), 1_900_000_000) == "release"

def test_decide_wait_before_deadline_without_proof():
    assert decide(TERMS, None, 1_900_000_000) == "wait"
    assert decide(TERMS, proof_hash("wrong"), 1_900_000_000) == "wait"

def test_decide_refund_after_deadline_without_proof():
    assert decide(TERMS, None, 2_000_000_001) == "refund"
    assert decide(TERMS, proof_hash("wrong"), 2_000_000_001) == "refund"

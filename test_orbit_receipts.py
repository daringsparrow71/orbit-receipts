import base64
import hashlib

import pytest

from orbit_receipts import (
    check_receipt,
    deliverable_hash,
    explorer_url,
    validate_amount,
)

BRIEF = b"# Research brief\nFindings with primary sources.\n"


def horizon_tx(digest: bytes, successful=True):
    return {
        "hash": "abc123",
        "memo_type": "hash",
        "memo": base64.b64encode(digest).decode(),
        "ledger": 123456,
        "created_at": "2026-12-23T00:00:00Z",
        "source_account": "GCLIENT",
        "successful": successful,
    }


PAYMENT_OP = {
    "type": "payment",
    "asset_type": "native",
    "from": "GCLIENT",
    "to": "GAGENT",
    "amount": "25.0000000",
}


def test_hash_is_sha256_and_fits_memo():
    digest = deliverable_hash(BRIEF)
    assert digest == hashlib.sha256(BRIEF).digest()
    assert len(digest) == 32  # Stellar memo hash size


def test_tampered_deliverable_changes_hash():
    assert deliverable_hash(BRIEF) != deliverable_hash(BRIEF + b"edited")


def test_valid_receipt():
    verdict = check_receipt(horizon_tx(deliverable_hash(BRIEF)), [PAYMENT_OP], deliverable_hash(BRIEF))
    assert verdict["valid"] is True
    assert verdict["payments"][0]["amount_xlm"] == "25.0000000"


def test_wrong_file_fails_verification():
    verdict = check_receipt(horizon_tx(deliverable_hash(BRIEF)), [PAYMENT_OP], deliverable_hash(b"other"))
    assert verdict["valid"] is False
    assert verdict["memo_matches_deliverable"] is False


def test_no_payment_fails():
    verdict = check_receipt(horizon_tx(deliverable_hash(BRIEF)), [], deliverable_hash(BRIEF))
    assert verdict["valid"] is False


def test_text_memo_is_not_a_receipt():
    tx = horizon_tx(deliverable_hash(BRIEF))
    tx["memo_type"] = "text"
    verdict = check_receipt(tx, [PAYMENT_OP], deliverable_hash(BRIEF))
    assert verdict["valid"] is False


@pytest.mark.parametrize("bad", ["0", "-1", "abc", "1.12345678"])
def test_invalid_amounts_rejected(bad):
    with pytest.raises(ValueError):
        validate_amount(bad)


@pytest.mark.parametrize("good", ["1", "0.0000001", "25.5"])
def test_valid_amounts_accepted(good):
    assert validate_amount(good) == good


def test_explorer_urls():
    assert explorer_url("h", "testnet") == "https://stellar.expert/explorer/testnet/tx/h"
    assert explorer_url("h", "public") == "https://stellar.expert/explorer/public/tx/h"

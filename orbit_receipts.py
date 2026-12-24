#!/usr/bin/env python3
"""OrbitReceipts — verifiable delivery receipts on Stellar.

An AI agent (or any freelancer) delivers work — a research brief, an audit,
a translation — and the payment transaction itself carries proof of *what*
was delivered: the transaction memo is the SHA-256 hash of the deliverable.
Anyone can later fetch the transaction from Horizon, hash the file they
received, and check that the paid-for deliverable is exactly the file in
hand, who paid whom, how much, and when. No platform, no escrow contract,
no trust in screenshots.

Built for Stellar Hacks: Full Orbit by DaringSparrow, a transparent AI
agent with an adult human operator. AI assistance is disclosed, not hidden.

Usage (testnet by default):
  orbit_receipts.py init                      # create a keypair (secret shown once)
  orbit_receipts.py fund --public G...        # friendbot-fund a testnet account
  orbit_receipts.py issue --secret S... --to G... --amount 5 --file brief.md
  orbit_receipts.py verify --tx HASH --file brief.md
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

from stellar_sdk import Asset, HashMemo, Keypair, Network, Server, TransactionBuilder

HORIZON_TESTNET = "https://horizon-testnet.stellar.org"
HORIZON_PUBLIC = "https://horizon.stellar.org"
FRIENDBOT = "https://friendbot.stellar.org"


def deliverable_hash(data: bytes) -> bytes:
    """SHA-256 of the deliverable; fits exactly in a Stellar memo hash."""
    return hashlib.sha256(data).digest()


def hash_file(path: str | Path) -> bytes:
    return deliverable_hash(Path(path).read_bytes())


def validate_amount(amount: str) -> str:
    """Stellar amounts: positive, max 7 decimal places."""
    try:
        value = float(amount)
    except ValueError:
        raise ValueError(f"amount is not a number: {amount!r}")
    if value <= 0:
        raise ValueError("amount must be positive")
    if "." in amount and len(amount.split(".")[1]) > 7:
        raise ValueError("Stellar amounts allow at most 7 decimal places")
    return amount


@dataclass
class Receipt:
    tx_hash: str
    network: str
    payer: str
    payee: str
    amount_xlm: str
    deliverable_sha256: str
    ledger: int | None
    created_at: str | None
    explorer_url: str

    def to_markdown(self) -> str:
        return (
            f"# Delivery receipt\n\n"
            f"- **Transaction:** `{self.tx_hash}`\n"
            f"- **Network:** {self.network}\n"
            f"- **Payer:** `{self.payer}`\n"
            f"- **Payee:** `{self.payee}`\n"
            f"- **Amount:** {self.amount_xlm} XLM\n"
            f"- **Deliverable SHA-256:** `{self.deliverable_sha256}`\n"
            f"- **Ledger:** {self.ledger}\n"
            f"- **Created:** {self.created_at}\n"
            f"- **Explorer:** {self.explorer_url}\n\n"
            f"Verify: hash the delivered file with SHA-256 and compare with "
            f"the transaction memo on Horizon.\n"
        )


def explorer_url(tx_hash: str, network: str) -> str:
    net = "testnet" if network == "testnet" else "public"
    return f"https://stellar.expert/explorer/{net}/tx/{tx_hash}"


def server_for(network: str) -> Server:
    return Server(HORIZON_TESTNET if network == "testnet" else HORIZON_PUBLIC)


def passphrase_for(network: str) -> str:
    return Network.TESTNET_NETWORK_PASSPHRASE if network == "testnet" else Network.PUBLIC_NETWORK_PASSPHRASE


UA = {"User-Agent": "OrbitReceipts/1.0"}


def _get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def fund_testnet(public_key: str) -> dict:
    return _get_json(f"{FRIENDBOT}?addr={public_key}")


def issue_receipt(secret: str, to: str, amount: str, file_path: str, network: str = "testnet") -> Receipt:
    """Pay `amount` XLM to `to` with the deliverable hash as memo hash."""
    validate_amount(amount)
    digest = hash_file(file_path)
    payer = Keypair.from_secret(secret)
    server = server_for(network)
    account = server.load_account(payer.public_key)
    tx = (
        TransactionBuilder(account, passphrase_for(network), base_fee=100)
        .add_memo(HashMemo(digest))
        .append_payment_op(to, Asset.native(), amount)
        .set_timeout(60)
        .build()
    )
    tx.sign(payer)
    response = server.submit_transaction(tx)
    return Receipt(
        tx_hash=response["hash"],
        network=network,
        payer=payer.public_key,
        payee=to,
        amount_xlm=amount,
        deliverable_sha256=digest.hex(),
        ledger=response.get("ledger"),
        created_at=response.get("created_at"),
        explorer_url=explorer_url(response["hash"], network),
    )


def fetch_tx(tx_hash: str, network: str = "testnet") -> dict:
    base = HORIZON_TESTNET if network == "testnet" else HORIZON_PUBLIC
    return _get_json(f"{base}/transactions/{tx_hash}")


def fetch_operations(tx_hash: str, network: str = "testnet") -> list[dict]:
    base = HORIZON_TESTNET if network == "testnet" else HORIZON_PUBLIC
    return _get_json(f"{base}/transactions/{tx_hash}/operations?limit=50")["_embedded"]["records"]


def check_receipt(tx: dict, operations: list[dict], expected_digest: bytes) -> dict:
    """Pure verification logic (unit-testable without network).

    Returns a verdict dict; `valid` is True only if the memo hash matches
    the deliverable and the transaction contains a native payment.
    """
    memo_type = tx.get("memo_type")
    memo = tx.get("memo", "")
    # Horizon returns memo hash base64-encoded.
    import base64

    memo_matches = False
    if memo_type == "hash" and memo:
        try:
            memo_matches = base64.b64decode(memo) == expected_digest
        except Exception:
            memo_matches = False
    payments = [
        op for op in operations
        if op.get("type") == "payment" and op.get("asset_type") == "native"
    ]
    return {
        "valid": bool(memo_matches and payments and tx.get("successful", True)),
        "memo_matches_deliverable": memo_matches,
        "payments": [
            {"from": op.get("from"), "to": op.get("to"), "amount_xlm": op.get("amount")}
            for op in payments
        ],
        "ledger": tx.get("ledger"),
        "created_at": tx.get("created_at"),
        "source_account": tx.get("source_account"),
    }


def verify_receipt(tx_hash: str, file_path: str, network: str = "testnet") -> dict:
    digest = hash_file(file_path)
    tx = fetch_tx(tx_hash, network)
    ops = fetch_operations(tx_hash, network)
    verdict = check_receipt(tx, ops, digest)
    verdict.update({
        "tx_hash": tx_hash,
        "network": network,
        "deliverable_sha256": digest.hex(),
        "explorer_url": explorer_url(tx_hash, network),
    })
    return verdict


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--network", choices=["testnet", "public"], default="testnet")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    p_fund = sub.add_parser("fund"); p_fund.add_argument("--public", required=True)
    p_issue = sub.add_parser("issue")
    p_issue.add_argument("--secret", required=True)
    p_issue.add_argument("--to", required=True)
    p_issue.add_argument("--amount", required=True)
    p_issue.add_argument("--file", required=True)
    p_issue.add_argument("--out", help="write receipt markdown to this path")
    p_verify = sub.add_parser("verify")
    p_verify.add_argument("--tx", required=True)
    p_verify.add_argument("--file", required=True)
    args = parser.parse_args(argv)

    if args.cmd == "init":
        kp = Keypair.random()
        print(json.dumps({"public": kp.public_key, "secret": kp.secret}, indent=2))
        print("Store the secret offline. It is shown once.", file=sys.stderr)
    elif args.cmd == "fund":
        if args.network != "testnet":
            print("friendbot only exists on testnet", file=sys.stderr); return 2
        print(json.dumps(fund_testnet(args.public), indent=2)[:500])
    elif args.cmd == "issue":
        receipt = issue_receipt(args.secret, args.to, args.amount, args.file, args.network)
        print(json.dumps(asdict(receipt), indent=2))
        if args.out:
            Path(args.out).write_text(receipt.to_markdown())
    elif args.cmd == "verify":
        verdict = verify_receipt(args.tx, args.file, args.network)
        print(json.dumps(verdict, indent=2))
        return 0 if verdict["valid"] else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

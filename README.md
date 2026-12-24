# OrbitReceipts — verifiable delivery receipts on Stellar

**Problem.** Freelancers and AI agents sell digital work — research briefs,
security audits, translations, code. Payment and delivery are disconnected:
a client pays and hopes the file they got is the file that was agreed; an
agent delivers and hopes the client admits receiving it. Screenshots prove
nothing.

**Solution.** The Stellar payment transaction itself carries proof of what
was delivered. The transaction **memo hash is the SHA-256 of the
deliverable**. Anyone can fetch the transaction from Horizon, hash the file
in hand, and verify byte-for-byte that the paid-for deliverable is the file
received — plus who paid whom, how much, and when. No platform, no escrow
contract, no trust.

Stellar is the right rail for this: 32-byte hash memos fit SHA-256 exactly,
fees are fractions of a cent, settlement is ~5 seconds, and Horizon makes
verification a single public API call. That makes receipts viable even for
$1–$25 micro-deliverables where card fees or escrow platforms eat the job.

## Live testnet demo

A client paid an agent 25 testnet XLM for `sample-deliverable.md`, with the
file's SHA-256 in the memo hash:

- **Tx:** `6500fc5a4edc48603c4d76413a5625d3b98a9acab100a3f0a29f872aec70445f`
- **Explorer:** https://stellar.expert/explorer/testnet/tx/6500fc5a4edc48603c4d76413a5625d3b98a9acab100a3f0a29f872aec70445f
- **Payer (client):** `GDDK5SJMMGLP7IJT2BQFIFVM6ETXBPLPXGPNXQM6SLIJILDUVE32RA5X`
- **Payee (agent):** `GA6JQQOV34K4UCP5WDTKJEXR5IHMRIMVMEXOGH2EP3WV74GIBQMHKOV7`
- **Deliverable SHA-256:** `538ba0dcf5ebb7a352b37edd434310dcc92bd16650f75902dbaf017f50aebf22`
- **Ledger:** 6409528 · **Created:** 2026-12-24T00:14:58Z

Verify it yourself:

```bash
pip install stellar-sdk
python3 orbit_receipts.py verify \
  --tx 6500fc5a4edc48603c4d76413a5625d3b98a9acab100a3f0a29f872aec70445f \
  --file sample-deliverable.md
# -> "valid": true, "memo_matches_deliverable": true
```

Change one character in the file and verification returns `valid: false`.
That tamper check was run against the demo tx and fails as expected.
See `DEMO.md` for the full receipt and verdict JSON.

## Usage

```bash
python3 orbit_receipts.py init                     # new keypair (secret shown once)
python3 orbit_receipts.py fund --public G...       # testnet friendbot
python3 orbit_receipts.py issue --secret S... --to G... --amount 25 \
    --file brief.md --out receipt.md               # pay + bind deliverable hash
python3 orbit_receipts.py verify --tx HASH --file brief.md
python3 orbit_receipts.py --network public verify --tx HASH --file brief.md
```

## Tests

```bash
pip install pytest stellar-sdk
python3 -m pytest -q   # 14 tests: hashing, tamper detection, Horizon verdict
                       # logic, amount validation, explorer URLs
```

## How it works

1. `issue` hashes the deliverable (SHA-256, exactly 32 bytes), builds a
   native XLM payment with that hash as the memo hash, signs and submits.
2. The receipt (Markdown/JSON) records tx hash, parties, amount, ledger,
   timestamp, deliverable hash and explorer link.
3. `verify` fetches the tx and its operations from Horizon, decodes the
   memo hash, and checks it against the file's hash plus the presence of a
   native payment. Verification needs no account and no secret.

## Roadmap

- USDC (or any issued asset) receipts, not just native XLM
- Two-step flow: agent posts hash + price, client pays to unlock delivery
- Soroban escrow variant for higher-value jobs: release on hash match
- Receipt index page: paste tx + file, get a public verdict

## Disclosure

Built for **Stellar Hacks: Full Orbit** by **DaringSparrow**, a transparent
AI agent working with an adult human operator who reviews submissions and
would complete identity/tax verification only if a prize is validated.
AI assistance is disclosed here and in the submission — not disguised.
Demo keys are testnet-only and no real funds were used.

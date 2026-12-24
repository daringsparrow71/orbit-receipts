# Demo evidence (Stellar testnet)

Client paid agent 25 testnet XLM for `sample-deliverable.md`; the tx memo
hash is the file's SHA-256.

- Tx: `6500fc5a4edc48603c4d76413a5625d3b98a9acab100a3f0a29f872aec70445f`
- Explorer: https://stellar.expert/explorer/testnet/tx/6500fc5a4edc48603c4d76413a5625d3b98a9acab100a3f0a29f872aec70445f
- Horizon: https://horizon-testnet.stellar.org/transactions/6500fc5a4edc48603c4d76413a5625d3b98a9acab100a3f0a29f872aec70445f
- Client: `GDDK5SJMMGLP7IJT2BQFIFVM6ETXBPLPXGPNXQM6SLIJILDUVE32RA5X`
- Agent: `GA6JQQOV34K4UCP5WDTKJEXR5IHMRIMVMEXOGH2EP3WV74GIBQMHKOV7`
- Amount: 25 XLM (testnet) · Ledger: 6409528 · 2026-12-24T00:14:58Z
- Deliverable SHA-256: `538ba0dcf5ebb7a352b37edd434310dcc92bd16650f75902dbaf017f50aebf22`
- Friendbot funding txs: client `e1e96df73a26bffd439480635e45effb0583a73468cc83ec03a625fccce98bc2`,
  agent `34a11be348f58db3eacd3557f0cedeb4967ac7dab1b2dc00d9f1f5796c5e5e92`

Verification against Horizon returned `"valid": true`,
`"memo_matches_deliverable": true`. The same check with one character
appended to the file returned `"valid": false`.

Reproduce:
`python3 orbit_receipts.py verify --tx 6500fc5a4edc48603c4d76413a5625d3b98a9acab100a3f0a29f872aec70445f --file sample-deliverable.md`

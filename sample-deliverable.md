# Sample deliverable — research brief

Question: can a payment transaction prove what work was delivered?

Answer: yes. Put the SHA-256 of the deliverable in the Stellar memo hash.
The client pays, the agent delivers the file, and either side (or a third
party) can verify on Horizon that the file in hand is byte-for-byte the
file the payment referenced. Tampering with one character changes the
hash and fails verification.

Sources: Stellar memo types (32-byte hash memo), Horizon transactions API.
Demo receipt for this exact file is in DEMO.md.

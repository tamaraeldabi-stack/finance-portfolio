# Invoice tokenisation · Who can authorise a claim?

**Local prototype and ongoing research**

A token ledger can record claims against an invoice, but it cannot establish that the invoice is genuine. The prototype separates the evidence for backing from permission to issue or redeem claims.

## Simulated transaction

| Stage | Invoice backing | Outstanding tokens | Tokens redeemed |
|---|---:|---:|---:|
| Issue | $10,000 | 4,000 | 0 |
| Redeem | $9,000 | 3,000 | 1,000 |

The simulated redemption paid one mock dollar per token. The remaining balances reconcile to 2,900 tokens with the original holder and 100 with the buyer.

## Evidence and limits

A Solidity contract ran locally on Ganache. The JavaScript test suite passed 15 checks, including 13 adverse cases covering unauthorised actions, duplicate requests, stale evidence and invalid proposals. Test signers simulated separate approval roles. The exercise used mock cash and created no legal claim.

The next research question is whether an AI agent can review dated evidence and propose a transaction while leaving approval with a person. The local tests replayed fixed proposals. Live agent operation and public testnet execution remain unverified.

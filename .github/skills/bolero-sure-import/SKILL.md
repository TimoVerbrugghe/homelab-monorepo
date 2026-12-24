---
name: bolero-sure-import
description: 'Import Bolero brokerage history into Sure from the browser. Use for new ETF trades, cash activity, KBC funding transfers, reconciliation, or price tracking.'
license: Complete terms in LICENSE.txt
---

# Import Bolero activity into Sure

Use this skill when asked to synchronize Bolero brokerage transactions with
Sure, reconcile deposits from a checking account, or check investment prices.
Follow the [import workflow](./references/import-workflow.md) for discovery,
matching, safe writes, and verification.

## Prerequisites

- The user identifies the Bolero and Sure accounts and authorizes the requested
  changes. An existing import request is not authorization for unrelated
  accounts, changes, or credentials.
- Use the browser-use skill for the authenticated Bolero tab and, if needed,
  Sure's trade editor. Follow its current setup, tab ownership, sensitive-step
  handoff, and Code Mode instructions. Do not bypass browser permissions.
- Discover the current Sure tools and schemas. Use the Sure MCP where it
  supports the operation; use an authorized Sure interface for trades if it
  does not. Do not assume a prior session's API key is reusable.

## Gotchas

- **A securities row and its settlement cash row can be one purchase.** Import
  one trade, not a second cash debit. Compare the detail and transaction
  reference before deciding.
- **Trades are not known to be idempotent.** Check existing records before
  every creation and reread after an uncertain result; never blindly retry.
- **Check the persisted price and total.** A Sure creation form has interpreted
  a three-decimal price as a thousands-grouped integer. A four-decimal input in
  the edit form worked in one observed version; verify after saving and reload.
- **Preserve transfer posting dates.** Match a broker deposit to the existing
  checking debit; do not generate another checking transaction or accept an
  ambiguous suggestion. Coordinate with other sessions writing those records.
- **Do not force balances to match.** Broker settlement rounding and Sure's
  fractional-cent arithmetic can differ. Investigate discrepancies without
  changing accurate trades or inventing adjustment entries.
- **Quotes are not necessarily real time.** Verify the exact exchange, currency,
  provider, quote timestamp, and delay. A successful lookup or refresh does not
  prove streaming or real-time coverage.

## Privacy

Financial records, screenshots, account identifiers, transaction references,
credentials, and access tokens are private. Do not put them in the repository,
PRs, public logs, or third-party services. Never inspect browser credential
stores or ask for secrets in chat. Keep any necessary working journal private,
restrict its access, and remove temporary copies when no longer needed.

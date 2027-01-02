# KBC extraction and Sure reconciliation

## Scope and privacy

Identify the user-requested accounts, history window, and whether the task is
preparation, import, or transfer review. Use the existing Sure account where
appropriate; distinguish linked accounts from manual accounts. Never create an
account, write a transaction, adjust a balance, or review a transfer unless the
requested action covers it.

Create a user-private directory outside the repository for raw downloads,
normalized ledgers, a manifest, and an append-only journal. Use restrictive
permissions and do not send private data to third parties. Do not copy
identifiers, transactions, balances, OAuth URLs, or credentials into public
artifacts. Treat hashes and journals as sensitive too.

## Extract and reconcile

1. Use the browser-use skill for the user's existing KBC tab. Confirm account
   identity and currency before exporting; handle login, authentication,
   permissions, and sensitive prompts by handing them to the user. Do not
   inspect browser stores, cookies, or private network traffic.
2. Record a known balance and observation cutoff when available. Export each
   available year or other bounded interval using the site's controls; retain
   raw originals, record interval, row count and source-file checksum, and
   inspect the oldest boundary. Do not assume card exports have the same
   controls, sign conventions, or availability as deposit accounts.
3. Normalize booking and value dates, signed amounts, currency, descriptions,
   counterparties, references, and any status fields. Preserve source order,
   original rows, and distinct occurrences even when rows are identical.
   Record gaps, overlapping exports, pending entries, reversals, and
   uncertainties rather than silently dropping them.
4. Where running balances exist, verify every balance transition and reconcile
   the latest exported balance to the balance at the same cutoff. The balance
   immediately before the first exported transaction is a reconciliation
   figure, not necessarily the account's original opening balance. If balances
   or status information are unavailable, explicitly report the limitation.
5. Before importing, fetch complete current Sure account and transaction
   pages. Verify the destination identity, currency, provider linkage, and
   balance. Match bank and Sure entries one-to-one using direction, amount,
   dates, counterparties and distinctive references or times. Account for
   date shifts and genuine repeats. Report unmatched or ambiguous entries;
   never treat a heuristic match as certain just to make totals agree.

## Import only when requested

- Use the Sure MCP tools, following the user's chosen import method. Check the
  live tool schemas: the transaction create tool's sign convention is negative
  for money in and positive for money out, while transaction reads return
  positive amounts with a separate classification. Card liability conventions
  and refunds require explicit verification rather than a deposit-account
  assumption.
- Preserve the original bank row and create a stable per-occurrence external ID
  with a consistent source, if the live tool supports idempotency. Validate
  uniqueness and check current Sure records before writing. A hash alone does
  not distinguish two identical source rows.
- Journal confirmed writes durably. Stop on errors or uncertain outcomes; before
  resuming, reread Sure and reconcile the journal and live ledger. Retry only
  where the tool's documented idempotency makes the exact request safe.
  For batch clients, do not share an MCP session concurrently across workers;
  bound concurrency and record each confirmed result. Never expose OAuth
  tokens or authorization codes, and let the user approve OAuth in the browser.
- Do not use the manual-account opening-balance tool on linked accounts.
  Verify all imported rows one-to-one, account balances, and transaction counts
  after writing. Note that later provider synchronization and historical
  balances may remain unverified.

## Transfer review

Inspect the current pending transfer and both underlying source records before
confirming. Require reciprocal account identity, opposite signed amounts,
currency and compatible dates, plus a unique counterpart. Use bank timestamps,
value dates, references, and descriptions to distinguish repeated amounts;
statement order is a convention, not proof. Some pending suggestions pair a
correct account with the wrong transaction. Reject or re-pair only within the
user-authorized scope, reread state before each change, and verify afterward.
Leave ambiguous cases pending with sufficient details for user review.

Report counts, coverage, balance cutoff, unresolved overlaps and transfer
suggestions, and all unverified assumptions. Keep sensitive detail private.

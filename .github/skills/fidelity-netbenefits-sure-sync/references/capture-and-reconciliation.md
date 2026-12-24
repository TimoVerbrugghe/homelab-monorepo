# Capture and reconciliation

Read this when gathering Fidelity activity and comparing it with previous runs.
All examples describe procedures, not the user's account or actual data.

## Prepare private state

- Use the existing private archive if present. Preserve the reusable normalized
  CSV, source captures, staging batch, and append-only execution journal.
  Restrict the directory and files to the user; never place them in a worktree
  or an automatically published artifact.
- The prior backfill used `Sure API staging/Fidelity Sure API batch.json`,
  `Fidelity normalized ledger.csv`, and `Sure execution journal.jsonl`.
  The batch's `events` have `id`, `kind`, source references, dates, and event
  details; journal lines use `source_id`, `kind`, `phase`, and, when known,
  `server_id`. Treat the latest journal record for each source ID as its
  current state: `starting` is uncertain, `created` needs verification,
  `verified` is not proof of present server state, and `removed` is not an
  active mapping. Preserve the full history and read back Sure records.
  Historical batch flags describe that snapshot, not current live state.
- Do not replay `execute_backfill.py`: it is a one-time historical runner with
  fixed targets and repair logic. Do not copy its account IDs, dates, values,
  or credentials into the repository. Extend the private ledger and journal,
  or maintain a compatible private companion with explicit links to them.
- Establish an exclusive local run lock before snapshot, comparison, or writes.
  If another run may be active, stop rather than running concurrent imports.
  Keep the lock until verification and journal updates finish.

## Capture source records

1. Check the latest successful coverage and any unresolved or pending rows.
   Query Fidelity's brokerage **Transaction history**, using overlapping
   windows to catch late postings and corrections. Respect the page's actual
   date limits, pagination, sorting, filters, and time zone; record query
   windows, capture time, page counts, and any coverage gaps. A date-filtered
   result can contain earlier-dated entries, so inspect actual rows.
2. Prefer the site's native export when it genuinely produces a file. Verify
   its period, record count, and representative rows against the displayed
   table. If export fails, capture the complete rendered pages with the
   approved Browser interface and verify the row and page counts. Do not
   silently substitute an empty export. If older activity is unavailable,
   consult statements and trade confirmations. PDF Save choosers are a user
   handoff; browser-local blobs are not permission to extract browser state.
3. Preserve raw evidence separately from the normalized CSV. Record source
   document/page or capture/window, original reference if provided, activity
   and settlement dates, status, description, security, quantity, unit price,
   gross/net cash, currency, fees and withholding as actually shown. Preserve
   precision and sign conventions; represent missing values as unknown.
   Record corrections and reversals explicitly rather than overwriting evidence.
4. For share events, consult **View share details** in asset currency and
   relevant confirmations. Distinguish acquisition/trade date from settlement
   or posting date. ESPP history can describe contribution elections rather
   than brokerage cash; its quantities or net proceeds must not automatically
   be treated as USD costs. Statement summaries and EUR-converted lot displays
   are not substitutes for native-currency lot evidence.

## Identity and duplicate decisions

- Prefer a stable provider transaction/reference ID when actually present,
  scoped to the source account and event type. A confirmation and a statement
  may describe the same economic event: cross-reference them rather than
  importing each view. Keep related cash, tax, and stock legs distinct.
- For rows without provider IDs, preserve raw occurrence counts and a durable
  local ID per occurrence, with evidence and references to prior captures.
  Match overlapping captures as multisets, not sets. Establish stable matches
  using all available fields and supporting documents; positional page or row
  number alone is not stable if Fidelity reorders or inserts records. If
  identical occurrences cannot be distinguished or overlap is ambiguous,
  hold them for review rather than collapsing or duplicating them.
- Compare all pages of Sure cash transactions and trades, not only the newest
  date. Verify live account and security, source/external ID when supported,
  dates, sign, currency, exact quantity and amount, relevant notes/labels,
  status, and journaled server ID. Treat partial/uncertain writes as recovery
  cases. A matching source key with different values is a conflict, not a
  successful duplicate. Do not assume an unjournaled lookalike is the same
  transaction. Do not automatically delete, amend, or import corrections when
  the intended relationship cannot be established.
- Retain money-market sweep, reinvestment, exchange, and core-fund conversions
  as audit evidence; represent only the actual economic cash activity once.
  A core fund modeled as cash is not also a stock purchase. Do not ignore a
  genuine dividend, withholding adjustment, fee, sale, or external transfer.

## Reconcile

- Compare dated settled USD cash and the complete cash roll-forward. Compare
  quantities, native-currency book basis and open lots against Fidelity's
  **View share details**, allowing for documented sales or transfers out.
  Reconcile each event and each lot, not only account totals. Explain pending
  settlement, date, rounding, missing records, and unsupported activity; do
  not invent adjustments or assume missing early history means zero.
- Compare market value only after checking security identity, quote currency,
  quote date/time, price source, FX date/rate, and cash included. Sure's
  last-update timestamp may not identify the quote's effective date. If the
  price is missing or stale, report the discrepancy separately from quantity
  and basis. Refresh only through a supported control; verify the result and
  never overwrite historical cost to make the value match.
- Update the private CSV and journal with new outcomes, source coverage, held
  cases, and reconciliation evidence. Report unknown tax treatment as unknown;
  book or purchase cost is not necessarily tax-adjusted basis.

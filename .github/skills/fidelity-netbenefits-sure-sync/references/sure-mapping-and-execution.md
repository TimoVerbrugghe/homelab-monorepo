# Sure mapping and execution

Read this before any Sure write. Verify behavior and schemas against the
installed version: reference behavior observed in Sure `v2026.12.9` is a
starting point, not a promise about later versions. Use supported MCP/API or
the Sure browser UI, not direct database edits or the CSV importer. Do not
create a test transaction in the live brokerage merely to probe a hypothesis.

## Preflight and recovery

- Confirm the target existing brokerage's account ID, currency, permissions,
  current cash, transactions, trades, holdings, lot IDs, and transfer states.
  The same ticker can resolve to a different instrument: verify the security's
  name, exchange, currency, and exact live security ID on each trade readback.
  Do not remap an existing holding merely to repair market prices.
- Check MCP/API discovery or the installed API documentation for actual
  endpoints, input fields, labels, pagination and readback. In the reference
  version, cash transactions support `source` plus `external_id`; trade
  creation has no equivalent create-time idempotency key and holding/lot
  basis needs the web editor. These capabilities may change.
- Maintain a private append-only journal with one event ID, action, intent,
  state, timestamp, target, relevant immutable source attributes, returned
  server ID, and verification result per step. Record and flush `starting`
  before a mutation, `created` immediately after a response, and `verified`
  only after server readback. Journal each dependent step, including labels,
  transfer matching and lot-basis saves. Protect and retain prior records.
- On timeout, transport failure, or unexpected response, stop the affected
  event and dependents. Re-read all relevant live records and the journal,
  including asynchronous processing. A known server ID permits targeted
  recovery; a `starting` trade without an ID requires a unique, evidence-backed
  match across all candidates and other journaled IDs. A zero-match read
  immediately after an uncertain request is not proof it cannot still commit.
  If outcome is uncertain, stop and report; never blindly retry or delete.
  Resume multi-step operations from observed state, not the first step.
- On a verified cash source/external-ID match, compare every relevant field
  before skipping. If the installed version does not guarantee idempotency
  for those keys, use the same uncertain-write procedure as for trades.
  Preserve genuine duplicate occurrences as separate source IDs.

## Classify activity

| Fidelity activity | Sure treatment and checks |
| --- | --- |
| Gross dividend, withholding, adjustment, interest or actual fee | Preserve separate signed, dated cash events and original currency. Use supported labels/categories; withholding is not a broker fee. Verify cash and reporting independently. |
| ESPP payroll funding and purchase | Link the evidence for the payroll credit to its associated purchase. Record cash funding only when it entered the brokerage; a contribution election is not a transaction. Preserve trade and settlement dates. Verify the supported `Transfer`-style classification excludes the credit from duplicate income while preserving cash. Do not fabricate a checking-account debit. Post a purchase only after its funding dependency is verified. Record actual purchase outlay and source quantity; retain confirmation quote separately when it differs. |
| Noncash share deposit or award | Establish source quantity, exact security, acquisition date and native-currency lot cost. Use a supported zero-cash share-transfer path only after verifying behavior for the deployed version. Save the documented **per-lot** cost, not an aggregate holding override; verify the individual lot, manual cost, quantity and zero net cash after synchronization. Unknown basis stays unknown, not zero. |
| Sale, share transfer out, or other security action | Preserve quantity, cash proceeds, dates, fees and linked lot evidence when available. Verify the deployed representation and effect on holdings and cash; hold unsupported or ambiguous corporate actions. Do not assume previously held shares are empty forever. |
| Withdrawal or incoming transfer | Record the Fidelity side once. Match an already existing counterpart only with a documented reference or the user's explicit confirmation of that particular pair. Verify direction, accounts, currencies, amounts, dates, and existing link state. Do not create a duplicate counterpart or infer FX, fees, or relationships from equal amounts alone. |
| Money-market sweep/conversion | Keep source rows for audit. When the core fund is modeled as cash, avoid recording both the fund movement and the same underlying cash event. Verify the full cash roll-forward. |

For a funding credit, a tightly scoped, previewed rule may be necessary if
the installed transaction API cannot set the investment activity label. Match
only the intended account and unambiguous source identity; inspect the full
preview, verify affected labels and reporting, then deactivate any temporary
rule. Do not apply a broad rule or rewrite unrelated historical entries.

## Noncash multi-step safeguard

In the reference version a trade create requires positive quantity and price,
and an amount-only update can set an inbound buy to zero cash and `Transfer`.
The create temporarily changes cash until the update succeeds. A transferred
lot needs its explicit manual cost; price on the trade alone is not sufficient.
The user has previously permitted per-lot UI editing, but revalidate the
supported route on the deployed version using documentation or an isolated
disposable environment, not a speculative live test.

Only proceed when all steps and recovery are supported: journal intent, create
one trade, immediately record its ID, verify the exact security and quantity,
set zero amount and the correct label, read back, locate its derived lot via
the trade ID, set its documented cost, and verify cash, manual cost, and lot
after sync. Do not start another noncash event while one is incomplete. If any
step fails, record the partial state and stop; do not silently leave an
artificial cash-funded purchase or attempt an unverified compensating trade.
Use stable lot IDs where available, not date alone, for repeated lots.

## Finish

Read back each imported and pre-existing source mapping, including paired
funding and transfer links. Reconcile the change in cash and quantities to
source activity, compare open lots and documented costs with Fidelity, and
verify that temporary rules have been deactivated. Preserve a reusable private
CSV plus the append-only journal. If no new eligible activity exists, make no
writes and report that outcome. Clearly distinguish complete reconciliation
from held events, pending settlement, unmatched transfers, stale prices, and
unresolved uncertain writes.

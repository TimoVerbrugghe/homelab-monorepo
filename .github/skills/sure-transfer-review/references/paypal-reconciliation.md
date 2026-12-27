# Reconcile PayPal settlement legs

Use this workflow only with explicit authorization to reconcile the ledger,
import missing statement transactions, and correct independently proven wrong
links. Continue to apply the private policy, recipient exclusions, approved
date exceptions, and nondestructive preview requirements in the parent skill.

## Source evidence

- Read all original statement files and every page of the relevant live
  accounts. Parse UTF-8 BOMs and decimal-comma amounts without floating-point
  rounding. Record source coverage, checksums, and outcomes privately.
- Distinguish the merchant purchase, funding credit, merchant refund, and
  bank/card withdrawal. A refund is not a funding credit, even when the amounts
  agree. Keep purchases and refunds as separate ordinary transactions.
- Deduplicate an event's monetary row and later Processing, Completed, or
  Memo states by source transaction identity, direction, and currency.
  A later state can supply the missing bank reference without representing
  another movement. Preserve the original monetary date.
- A funding row marked Pending can be proven settled by the corresponding
  completed purchase and unique, exact-reference actual bank debit. Temporary
  authorization wording alone does not negate a proven settled debit; it also
  does not prove that a refund occurred.
- Check later reversal and denial records before importing. A reversed deposit
  or denied withdrawal is not a settled bank movement. An independently
  recorded recovery credit needs its own corroborated bank counterpart; do
  not substitute the reversed original payment.
- For foreign-currency purchases, follow the original conversion records
  through the same payment identity. Match the actual settlement currency
  funding credit to the bank debit. Preserve the foreign-currency merchant
  entry; do not manufacture exchange legs or infer an exchange rate.
- Compare complete references, rails, own-account/card identifiers, and
  direction. A bank reference with an identifying rail prefix can corroborate
  the same entire source reference; preserve both original values. Do not
  strip arbitrary prefixes or match partial references, common mandates,
  recurring agreements, or amounts and nearby dates alone.
- Repeated purchases can share a booking or billing agreement. Distinct source
  payment IDs and distinct actual settlement references can identify their
  separate funding legs without deleting or hiding either merchant charge.
  Duplicate imports and explicitly withheld pairs still require withholding.
- For partial refunds, reconcile each authentic withdrawal separately against
  its own payout reference. For grouped settlements, require explicit evidence
  identifying the constituent payments and an exact currency-consistent sum.
  A coincidental sum, row ordering, or numerical reference ordering is not
  sufficient to choose otherwise ambiguous counterparts.
- Live notes can be empty even when the original export contains identifying
  `Item Title`, `Subject`, or `Note` fields. Inspect those fields before
  declaring a purchase's purpose unknowable. Bind the evidence to its source
  transaction identity, exact monetary date, net amount, currency, direction,
  and normalized merchant. Exclude General Authorization rows: an authorization
  and its actual payment can share a title and amount without being two
  monetary events. A generic merchant name does not identify a subscription,
  physical purchase, digital product, or donation.

## Applying and verifying

1. Build a private source-event ledger. Mark each event as already verified,
   actionable, reversed/denied, evidence-held, or unreviewed. Exhaust the
   unreviewed set; an empty Auto Matches page is not complete reconciliation.
   After a chronological pass, join every original settlement event against
   the live imports by source identity. A completed cursor or matching total
   alone does not prove that no individual event was skipped.
2. Refresh the intended bank/card leg and any existing transfer. For a proven
   wrong link, preview unmatching, inspect attached fees, and preserve both
   transaction identities. Reject wrong pending proposals separately.
3. Import only an authentic missing settlement leg, using the source date,
   currency, positive magnitude plus income/expense type, stable source-event
   external ID, provenance label, and provider-sync protection. Never fabricate
   another account's debit, a merchant refund, or a balancing credit.
4. Refresh candidates after each write. Automatic matching can claim a freed
   bank leg for another wrong merchant refund. Reject that proven wrong
   proposal, refresh, and match the existing intended counterpart. Do not
   silently reverse a rejection of the intended pair.
5. Independently reread every changed transfer's confirmed status, intended
   counterpart, exact amount/currency, and movement kinds. Verify retained
   merchant entries separately and check for duplicate or unconfirmed imports.
6. Report new funding and return transfers, repaired links, rejected proposals,
   evidence-held events, and coverage limits separately. Leave provider balance
   syncing unchanged unless separately authorized: a correct transaction ledger
   can coexist with a provider-reported zero balance.
   A correctly confirmed card return can retain `cc_payment`. Check the actual
   income statement and retained merchant refunds before inferring report
   double-counting from that kind; do not add exclusion or account-type
   workarounds based on the label alone.
7. Resume an overlapping categorization session only after reconciliation
   coverage is exhausted. Explain genuine income versus refunds and internal
   transfers; do not classify inflows as fees. Generic exchange labels become
   crypto income only when original evidence proves crypto origin and no
   imported fiat counterpart exists. A proven fiat exchange remains fiat even
   when its other currency account has not been imported. Preserve confirmed
   exchange links rather than labeling their inflows as crypto income.
   Inspect the categorization outcome rather than treating message delivery as
   completion.
   Original records can prove a fiat exchange even when the MCP returns no
   candidates for its unequal, cross-currency legs. Preview the independently
   evidenced pair; if it returns `not_a_candidate`, report that capability
   limit and leave the pair unlinked. Do not equalize amounts, synthesize
   counterparts, or label the inflow Crypto to work around the rejection.

## Categorization verification

- Make category-only corrections without supplying names, notes, merchants,
  or tags. Independently reread every target and compare all non-category
  fields. Compare the complete remaining set by transaction ID, not only its
  count; clearing a wrong category can legitimately add an uncategorized row.
- If a rule application changes entries outside its preview, preserve the
  evidence and pause ledger-wide replays. Restore only independently verified
  unintended changes, then use narrow individual corrections. Do not infer
  which process caused the drift without evidence.
- Editing a rule can deactivate the entire rule, including unrelated merchant
  alternatives. Report that state explicitly. Do not call `apply_rule` merely
  to reactivate it: application also changes current matches and requires a
  fresh preview. Keep new or edited rules inactive while replay safety remains
  unresolved.

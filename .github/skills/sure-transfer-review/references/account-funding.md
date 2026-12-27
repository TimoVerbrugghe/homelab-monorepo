# Review account funding and migrations

Apply the parent skill's private policy, coordination pause, evidence checks,
and protection of confirmed links. Keep account identities, source records,
transaction IDs, and rule IDs outside Git.

## Provider-recorded currency exchanges

- When the user authorizes matching exchanges, require two actual own accounts,
  opposite directions, complementary currencies, and original records identifying
  one unique exchange operation. Compare source start/completion timestamps,
  recorded conversion amounts, and gross amounts less fees against the net legs.
  Same-day names alone do not prove a pair; unequal currency magnitudes are not
  permission to edit either amount.
- Read each saved transfer's status and exact counterpart. Preserve correctly
  confirmed pairs and distinguish them from unmatched legs and independently
  proven crypto-origin receipts.
- The native matcher can reject a source-proven cross-currency pair with
  `not_a_candidate`. Inspect an available supported manual matching workflow,
  but do not assume it offers more counterparts than the native candidate list.
  If no existing-counterpart action is offered, report the capability blocker.
  A target-account action can create a new transaction rather than link the
  existing one; never use it to manufacture an exchange counterpart.
- Do not add a generic name-based transfer rule, equalize amounts, classify a
  proven fiat exchange as Crypto, or bypass protected browser controls.

## Legal-entity balance migrations

- Search both names and original notes: a live owner label can hide the source
  migration description. Compare actual Sure account identities, not owner
  names or the provider's old/new legal-entity wording.
- Apply an approved cross-account Services categorization only after verifying
  two different Sure accounts, opposite directions, exact currency and amount,
  and the unique original migration event.
- Two opposite legs in the same Sure account do not satisfy that condition.
  Leave their categories unchanged unless correcting an independently proven
  error, such as a Crypto label on an original fiat migration. Preserve both
  ledger legs, amounts, dates, and provider synchronization.
- Ordinary transaction rules cannot compare one row's account with its
  counterpart's account. Keep the relational check in the reviewed workflow;
  do not activate a blanket migration-name rule that also catches same-account
  entries.

## Payroll employee stock purchase plan funding

- With user or payroll evidence that an inflow represents withheld payroll
  funding an employee stock purchase plan, categorize the brokerage cash funding
  as Investment Contributions, not Fees or another salary receipt. Preserve
  separately recorded stock purchases and their investment activity.
- Do not invent a checking-account debit or match the contribution against a
  net salary receipt: payroll withholding need not have a separate bank leg.
- Reuse an existing scoped rule. Require the exact brokerage account, exact
  funding label, identifying import provenance, and income direction together.
  Preview the full matching ID set before applying; a sample smaller than the
  total is not a complete scope check.
- **Category, activity label, and movement kind are distinct.** In the observed
  Sure version, setting the investment activity label to `Contribution` made
  payroll funding count as report income, while `Transfer` kept it outside
  earned-income reports. Retain Investment Contributions as the category and
  use the independently verified funding activity label. Do not assume the
  category alone suppresses income or creates a confirmed transfer.
- Compare the account-filtered income statement before and after activity-label
  changes. Correct unintended report effects before leaving the rule active.
  Preserve ledger amounts, currencies, dates, balances, notes, names, merchants,
  tags, and provider synchronization.
- Override locked fields only for an explicitly authorized, fully reviewed
  scope and only the intended actions. Do not replay unrelated rules.
  Independently reread every affected entry and the rule's final active state.
  Report newly categorized rows separately from rows already correctly
  categorized and from investment activity changes.
- Compare remaining uncategorized IDs and retained fields, not just totals.
  Investigate concurrent rule runs before attributing unrelated changes to this
  pass; preserve separately authorized edits rather than reverting them.

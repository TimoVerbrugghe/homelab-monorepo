# Review and reporting

## Transaction types that need owner input

Do not create rules for these without a purpose. List each in the report with
the question to ask and a possible treatment.

| Transaction type | Ask the owner | Possible treatment |
| --- | --- | --- |
| PayPal direct debits without a seller | Underlying seller or subscription, especially recurring small amounts | Subscription, shopping or another expense; never Income for an outflow |
| Person-to-person payments | Reimbursement, gift, loan, own-account transfer or household contribution | Use the purpose, not the person's name |
| Mixed-purpose reimbursements | Whether to split between groceries, pharmacy, parking or utilities | Keep existing intentional classifications until confirmed |
| Card settlements | Whether the card purchases are imported separately | Usually transfer or payment treatment; avoid double counting |
| Revolut top-ups, exchanges and balance migrations | Ownership and the matching account | Transfer or exchange, not spending |
| Crypto exchange or broker receipts | Proceeds, returned principal or earnings | Do not treat the gross receipt as earnings |
| Opaque incoming mobile payments | Salary, reimbursement, sale, gift or own transfer | A positive direction alone does not prove Income |
| Prepaid-card loads and adjustments | What the prepaid instrument is | Do not assume Utilities |
| Municipality payments | Service, childcare, tax, fine or other | The municipality name alone is not enough |
| Truncated or opaque merchants | Receipt or full merchant identity | Merchant-specific rule only after confirmation |
| Payments to a third party's savings account | Gift, reimbursement, loan or other purpose | Not the owner's Savings category |
| Fund subscriptions and redemptions | Contribution, rebalance or earnings | Redemptions are not automatically earnings or new contributions |
| Restaurant-like names without a keyword | Whether the venue is a restaurant, hotel or shop, especially large amounts | Food & Drink only once confirmed; never a Shopping fallback |
| Airport spend | Parking, food, retail or lounge | Airport name alone is not enough |
| Toilet fees and fuel-station micro-charges | Whether they belong to Transportation & Parking or Food & Drink | One owner decision, then a rule |
| Spa, attraction and package-holiday labels | Entertainment, Healthcare or Travel | Per-merchant decision |
| Foreign utilities, eSIMs, exam fees and one-off services | What the service is | Utilities, Subscriptions, Services (exam and certification fees) or another category once known |
| Government, court or justice-service payments | Fee, tax or service | Owner decision per body, then one rule; the body also appears on bank accounts and old rows can be mislabelled |
| Venue-named small charges (exhibition centres, malls, airports, hotels) | Parking, tickets, catering or a drink | One owner decision per venue; never from the venue name alone |
| Foreign utility descriptors on a trip | EV charging or another service | Transportation & Parking only after the owner confirms; exact descriptor |
| Possible duplicate imports (export key suffix `:2` or `:3`) | Whether the same payment was imported twice | Report only; never delete from this skill |

## Researching opaque merchants

After the owner says to check the internet, search for the public business
name only. Never put amounts, dates, account numbers or the owner's name in a
query. Treat a match as confident only when the business type and place are
plausible for the transaction; when several businesses share a name, or
the descriptor is a short code or an individual's PayPal handle, leave the row
uncategorized and ask. Public search tools can be rate limited (about 20
requests per minute): send at most 8 per minute and wait after a limit error.
Record the public source for each confident match in the private report.
For chain descriptors that carry a store number, check that the number resolves
in the chain's public store locator and that made-up numbers do not; that is
stronger evidence than a look-alike descriptor.
When the owner answers a question about a merchant, search the whole ledger
for it before writing the rule: the same business often appears on other
accounts under longer descriptors and sometimes under a wrong legacy label.
Apply only the proposals the owner approved; leave the rest uncategorized and
mark them as awaiting approval in the report.

## Applying owner confirmations

Preserve the owner's answer and its source in the private policy. Distinguish
business identity from the owner's reporting preference, and resolve category
names against the live hierarchy. Record any validated alias, such as a purpose
description mapped to an existing category, rather than silently inventing one.

Search and preview across every account. For short codes and general payment
processors, use exact confirmed descriptors, never a processor-wide prefix.
Physical hardware requires the confirmed descriptor, amount and currency;
keep it separate from games and subscriptions sold by the same vendor.

Remove answered purpose questions from the uncertainty queue, but retain
independent duplicate, overlap and transfer-semantic holds. A confirmed purpose
with an explicit execution hold belongs in a separate held table, not in the
unanswered-purpose count. If the owner explicitly releases category-only changes
on a linked movement, preserve its saved status, counterpart, kind and balances.
An owner-selected Crypto reporting bucket does not calculate earnings or gains.

## PayPal statement review

Separate the payment provider, underlying seller and actual product:

- Mine product-description tails after removing import metadata such as
  timestamps, gross/fee/net values, transaction IDs and references. Simulate
  notes-based rules against both the raw and sanitized notes; report matches
  that exist only in metadata rather than trusting them.
- Use explicit subscription names or billing-period descriptions for
  Subscriptions. A repeated amount, preapproved-payment type, or Apple,
  Google, Microsoft or Digital River name alone does not identify the product.
- Keep games, desktop utilities and physical gaming accessories distinct.
  A marketplace's general business does not establish what a particular
  purchase was. Verify the product when the notes identify it.
- Distinguish Uber rides from food delivery using product or trip evidence;
  an Uber Payments descriptor alone is insufficient.
- Treat an explicitly identified refund like the underlying purchase, not
  earned Income. Distinguish it from wallet funding, currency exchange or a
  broker's gross receipt, whose purpose still needs review.
- Reconcile transfer-state differences before category writes. `is_transfer`
  reflects transaction kind, not confirmed-link status, and imports can restore
  movement kinds on existing links. Inspect actual saved status and counterpart
  evidence; flag changes do not establish confirmation time or actor. A wallet CSV
  Exchange row can share an amount and timestamps with a separate Card
  Payment row; that does not establish a PayPal funding transfer. If a retail
  PayPal row appears as a movement, do not restore its spending
  category solely from the merchant name. Hold both linked legs and any
  associated card-debit candidate while the transfer reviewer checks source
  semantics. Preserve links, notes and balances; never automatically unlink
  those cases from this skill. Recategorize a held leg only under an explicit
  category-only release, with fresh saved-state checks and unchanged other fields.
- Historical overlap lists are candidates, not confirmed duplicate purchases
  or transfers. Revalidate them against current rows; do not delete, exclude,
  synthesize counterparts or approve links from a stale list. If coordination
  holds category edits on candidates too, retain those rows until released.
  Separately count rows held for overlap and rows needing product evidence;
  the two groups can intersect.
- Audit all rows, but apply only individually supported changes within the
  authorized scope. Record held current labels as unverified, not accepted
  classifications, and never present an unapplied plan as completed work.

## Review queues for a remaining broad category

When a legacy category still holds many rows, split it into mutually exclusive
review queues so the owner can work through it. Assign each row once, using
the first matching test in this order, and use the combined, lowercased text
of the name, notes, payment rail and transfer account:

1. A transfer-account hint exists. Verify actual saved-transfer status
   independently of kind; a hint alone does not prove a confirmed match.
2. Payment rail is direct debit.
3. Text contains `paypal`.
4. Text matches `prepaid|pre-paid|lading|ontlading`.
5. Text contains `revolut`.
6. Text matches a card or terminal word (`bancontact`, `maestro`,
   `mastercard`, `visa`, `debetkaart`, `card payment`, `apple pay`,
   `google pay`, `terminal`).
7. Text matches a bank-transfer word (`overschrijving`, `instantoverschrijving`,
   `betalingsopdracht`, `standing order`, `bestendige opdracht`, `storting`).
8. Everything else.

[audit_transactions.py](../scripts/audit_transactions.py) implements these
queues with `--groups`. They are review aids, not new Sure categories; text
signals overlap, so never add separate keyword searches to the partition.

## Private report structure

Write the report outside the repository, for example in the session files, and
include:

1. Scope and snapshot times. Quote the read time of every count.
2. Distinct category corrections by confirmed mapping. Do not sum rule-run
   counters or operation counts. Separate native acknowledgments, fresh
   category readback and unresolved non-category differences; an acknowledgment
   does not verify metadata preservation.
   Separate already-correct matches from changed categories. Later owner
   decisions can supersede earlier clears: retain historical evidence and
   calculate final net changes from the baseline without double counting IDs.
3. Active rules table with the match count of the latest completed run.
4. Remaining broad-category review queues with direction counts.
5. An income audit: confirm every Income row is income-direction and list any
   unverified inflows.
6. Uncertain transaction types and the information needed (table above).
   Separate unanswered purposes from approved purposes still held for execution.
   Report gross crypto-source movements as the owner's reporting bucket, not
   realized profit, taxable income or a capital-gains calculation.
   For a newly added account also list rows cleared back to uncategorized,
   rows matched by the new rules outside the scoped accounts, and the
   movement rows (statement repayments, top-ups) left for transfer review,
   split into top-ups linked to a counterpart and top-ups without one.
7. Limits and coordination: which other reviews ran, whether category writes
   or queued jobs were in flight, and that transfer matching can clear
   categories on affected rows.

Never put the report, snapshots or amounts into Git.

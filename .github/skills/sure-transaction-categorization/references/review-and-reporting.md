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

## Review queues for a remaining broad category

When a legacy category still holds many rows, split it into mutually exclusive
review queues so the owner can work through it. Assign each row once, using
the first matching test in this order, and use the combined, lowercased text
of the name, notes, payment rail and transfer account:

1. A transfer-account hint exists. A hint on a standard, unconfirmed row is a
   proposal, not proof of a match.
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
   counters or operation counts.
3. Active rules table with the match count of the latest completed run.
4. Remaining broad-category review queues with direction counts.
5. An income audit: confirm every Income row is income-direction and list any
   unverified inflows.
6. Uncertain transaction types and the information needed (table above).
7. Limits and coordination: which other reviews ran, whether category writes
   or queued jobs were in flight, and that transfer matching can clear
   categories on affected rows.

Never put the report, snapshots or amounts into Git.

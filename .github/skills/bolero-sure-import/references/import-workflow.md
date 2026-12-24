# Bolero to Sure import workflow

This procedure records financial history; it does not place orders or move
money. Work only within the user's authorized scope. Record observations
privately and avoid exporting more data than needed.

## 1. Establish scope and current state

1. Identify the correct Sure brokerage account and funding checking account.
   Read account currency, current holdings, cash balance, and existing
   transactions over the entire requested period, including an overlap with
   previous imports. Paginate until complete. If the account mapping is
   ambiguous, stop rather than guessing.
2. Check for another session importing or reconciling the same accounts. Wait
   for conflicting writes to finish, then reread the affected state. Do not
   touch unrelated transfer suggestions.
3. Use the user's existing Bolero history tab where available. Claim and
   release user-owned tabs according to the browser-use skill. If the session
   needs sign-in, a code, or a browser permission, let the user complete that
   sensitive step. Do not read cookies, tokens, browser storage, or passwords.
4. On the history page, load additional rows with the visible **Laad meer**
   control, or its current localized equivalent, until it no longer offers
   more. Check the displayed date range, filters, and any remaining pagination;
   do not assume the initial viewport contains all history. Collect only
   relevant visible fields and open transaction details where needed.

## 2. Make a private reconciliation ledger

For each new or uncertain event, retain its broker reference, event type,
dates, currency, direction, amount, and matching Sure record ID and status.
For trades also retain security name, ISIN, exchange, listing currency,
quantity, execution price, gross, brokerage fee, tax, settlement total, trade
date, and settlement date as displayed. Use exact decimal arithmetic and
interpret decimal/group separators according to the displayed locale.

Compare transaction details, not only dates or amounts. Different purchases
can share a day, ticker, or amount. A broker reference is useful evidence but
may not exist in Sure; if several records remain plausible, stop for that
event rather than assuming either a duplicate or a missing trade. Check the
securities and cash history together: a purchase's security row on trade date
and cash debit on settlement date can describe the same trade. Correlate by
reference and details, and count it once.

Classify funding deposits, trades, reimbursements, fees, dividends, withdrawals,
and other events separately. Only import an event type when its economic
meaning and representation in the current Sure version are clear; leave
unrecognized corporate actions or ambiguous cash movements unresolved.

## 3. Import trades

1. For each missing purchase, open the detail and verify all fields against
   the ledger. Find the exact security in Sure by ISIN, exchange, ticker, and
   currency, not just a fuzzy name or ticker. Public examples previously
   resolved through Yahoo Finance include `IWDA.AS` on Euronext Amsterdam
   (ISIN `IE00B4L5Y983`) and `IMIE.PA` on Euronext Paris (ISIN
   `IE00B3YLTY66`), both EUR listings. Always verify the actual transaction;
   these examples are not a restriction on future holdings.
2. Create a **buy trade** in the brokerage account with the trade date,
   quantity, execution price, and currency. Enter the sum of brokerage fee and
   exchange tax as the fee when Sure offers only one fee field. Compare
   quantity times price plus fees with the broker's settlement amount, allowing
   only explained rounding. Do not separately create the purchase cash row:
   the trade itself changes the holding and brokerage cash.
3. Create one trade at a time and immediately record its Sure ID in the
   private ledger. If using a current authorized API, inspect its live schema
   and confirm the returned security ID: ticker search may select the wrong
   listing. Do not assume an idempotency key exists. If creation times out or
   its outcome is uncertain, reread transactions and holdings and identify the
   resulting record before any retry.
4. Reopen or reload each trade and verify the persisted listing, date,
   quantity, price, fee, and total. In one observed Sure version a
   three-decimal price in the creation form was misinterpreted as a
   thousands-grouped integer. When correcting a known incorrect created trade,
   the edit form accepted the exact price padded to four decimal places; blur,
   wait for autosave, reload, and confirm the persisted price and total. If it
   still does not persist correctly, stop and report the issue rather than
   creating a replacement.
5. Handle sales or other trade types only when their semantics, fees, taxes,
   and impact on holdings and cash are supported and verified in the current
   Sure interface. Otherwise leave them unresolved for review.

## 4. Import cash and match funding

1. For a genuine standalone reimbursement or other understood cash event,
   check for an existing matching Sure record before creating one with the
   correct date, currency, sign, and amount. Do not double-count a fee or tax
   already included in a trade.
2. For each broker funding deposit, locate the existing checking debit and
   independently compare amount, currency, direction, source/destination,
   dates, and counterparty evidence. Distinct posting dates can be legitimate;
   require enough evidence to identify one unique pair. If missing, already
   matched elsewhere, or ambiguous, leave it unresolved.
3. If the broker-side credit is absent, create it on its actual broker posting
   date. For Sure MCP cash entries, check the current schema and use its
   `(account, source, external_id)` idempotency support where available, with
   a stable identifier derived from the broker event. Keep identifiers private.
   Confirm the stored record and its date before matching.
4. Inspect the current transfer status and candidates. If the correct pair is
   already confirmed, leave it alone. If Sure proposes that exact pair, confirm
   it; otherwise use the current match operation to link the two existing
   records. Re-read both sides and verify the correct pair is confirmed with
   both posting dates preserved. Never reject unrelated suggestions.
5. Do not use a target-account shortcut without verifying its behavior: it can
   create a counterpart on the existing debit's date. Only consider it when
   dates truly match, the counterpart is absent, and the resulting pair can be
   verified. Never create a duplicate checking debit. Sure may classify
   investment transfers as `investment_contribution` and spending; report
   this behavior rather than silently changing the user's policy.

## 5. Verify and report

- Re-read all affected transactions and match statuses. Check each event
  against the private ledger, including any previously uncertain write.
- Compare holding quantities and cost basis with broker records, allowing for
  differences in basis calculation only when understood. Reconcile cash from
  opening balance plus standalone cash movements and trade settlements.
  Sure may retain fractional cents while Bolero rounds each settlement to
  cents. Explain any evidenced rounding difference; do not create adjustments
  or edit correct prices or fees merely to make balances equal.
- For price tracking, check the configured provider and exact listing in Sure,
  then compare a quote's timestamp and delay with the provider's own page.
  Sure's [market-data documentation](https://docs.sure.am/providers/market-data)
  describes synchronization, not a guarantee of streaming quotes. Yahoo
  quotes for the example listings have been labeled delayed; verify current
  coverage before making a claim.
- Report counts and categories imported, verified transfers, remaining
  ambiguities, reconciliation discrepancies, and whether quotes are live or
  delayed. Report private details only in the user's authorized context, never
  in a public issue or PR. Release claimed user tabs.

## Recovery

If authentication expires, use the applicable sign-in flow without collecting
credentials. If a write fails or its result is unknown, stop that event,
inspect live state, and resume only after determining whether it occurred.
Do not delete or alter an existing record just to make a retry possible. If a
wrong record was created, document its ID and impact privately and use an
authorized correction only after identifying the exact record; verify its
effects on holdings, cash, and transfer links.

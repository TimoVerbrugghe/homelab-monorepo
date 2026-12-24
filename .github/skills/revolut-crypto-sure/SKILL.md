---
name: revolut-crypto-sure
description: 'Reconcile Revolut crypto exports and Device MCP transaction details before importing holdings into Sure. Use for initial or incremental imports, fees, transfers, rewards, and duplicate prevention.'
---

# Reconcile Revolut crypto activity for Sure

Keep statements, account identifiers, balances, transaction details, and
credentials out of the repository. Do not assume a prior import completed.

## Reconcile source data

1. Read the supplied Revolut transaction CSV, tax report, and holdings statement
   where available. Record each source's cutoff and distinguish transaction
   dates from settlement and export dates; timestamps may not align.
2. Read the target Sure account's holdings and transactions and inspect its
   trades/imports where possible. Compare overlapping entries individually.
   Preserve distinct transactions with matching dates and amounts. If a prior
   write's result is uncertain, inspect Sure before retrying.
3. Use decimal arithmetic at asset precision. Classify deposits, purchases,
   card conversions, refunds, sales, ATM withdrawals, on-chain transfers, and
   rewards separately. Resolve pending, reverted, split, or missing entries.
4. With Device MCP, confirm the intended device and foreground Revolut app.
   In BTC activity, find a transaction; open a card payment, scroll to the linked
   BTC-to-fiat conversion, and record its full Sold, Fee, Price, and Amount.
   ATM details can show the full BTC fee directly. Refresh accessibility
   references after screen changes, use short bounded scrolling, and respect
   authentication and device permissions.
5. In sampled card conversions, the full BTC debit equaled CSV quantity plus
   the BTC fee; verify each match rather than assuming this for all exports.
   Fiat fees may be rounded. Tax-report sale quantities matched full debits in
   sampled cases, but check coverage and classification, especially ATM entries,
   on-chain withdrawals, and transactions after the report cutoff.
6. Reconcile each asset against a holdings snapshot at the same cutoff:
   opening quantity + verified inflows - verified full outflows = closing
   quantity. Do not assume an unexplained difference is a fee or adjust it away.

## Sure import gotchas

- **Recheck the deployed version.** At revision
  `11516da1e529cd6d335cc74040d152585cdf84a2`, the trade CSV importer labels
  positive quantities Buy and negative quantities Sell and has no fee column.
  It cannot faithfully classify all transfers or preserve separate fees.
- **Check the crypto subtype.** At that revision, an isolated API test against
  a manual `wallet` rejected a Sweep In with HTTP 422: manual trades require
  an investment or crypto `exchange` account. Do not silently change the target
  subtype or create another account to bypass this check.
- **Cash transfers are not crypto transfers.** At that revision, the trade
  form's Deposit and Withdrawal create cash transactions or transfers, not
  security-quantity transfers. Sweep In/Out change units and are treated as
  internal movements; an inbound sweep marks calculated basis unknown. However,
  the create form also books `qty * price + fee` as a cash movement. The API
  requires a positive price, even for an unknown-basis transfer.
- **Zero-cash trades are not yet a safe import method.** On an isolated
  exchange at that revision, amount-only API updates set both inbound and
  outbound sweeps to zero while retaining quantity and label; zero amounts
  persisted through one sync and the remaining holding's cost basis was null.
  The public update schema does not list amount, creation and update are
  separate writes, and repeating a synthetic create produced a duplicate.
  Reporting, partial-failure recovery, and the complete workflow remain
  unverified. Do not use this workaround for real data without resolving those
  gaps and verifying all required event types.
- **Individual trades support a fee.** The GUI and
  [trade API](https://docs.sure.am/api-reference/trades/create-trade.md) expose
  a currency-denominated fee; confirm how asset-denominated fees affect both
  units and proceeds before mapping them. Avoid counting a fee twice when a
  source's sold quantity already includes it. Card sales can also create cash
  proceeds that need an actual corresponding expense or other cash movement;
  check synced transactions first to avoid duplicates. At that revision, stored
  trade quantity has 18 decimal places and price 10, but fiat entry amount and
  fee have only 4; displayed amounts may be rounded further. Preserve exact
  source figures privately and account for rounding when reconciling.
- **Native NDJSON is not automatically lossless.** At the revision above,
  SureImport accepts Trade records, but its importer does not assign trade fees
  or activity labels and maps account records as part of the import. Do not
  assume it targets an existing account or preserves transfers without testing.
  The [preflight API](https://docs.sure.am/api-reference/imports/validate-import-content-without-creating-an-import.md)
  checks import content without publishing; it does not prove accounting
  semantics or duplicate safety.
- **Do not invent cost basis.** The value when an asset is received is not
  evidence of its original acquisition cost. Tax reports may list purchase
  dates and values; check whether they describe the original acquisition or
  an assumption about a transfer before using them as cost basis. Sure's
  [investment guide](https://docs.sure.am/guides/key-concepts/investment-accounts.md)
  describes unknown basis for incoming security transfers; verify that the
  actual creation path preserves this behavior.
- **Verify before writing.** Confirm security resolution, reward treatment,
  currency, fees, account mapping, and duplicate handling. The trade API's
  dividend, interest, and fee creation paths carry zero units. In an isolated
  test, interest and fee requests that included a quantity nevertheless
  created zero-unit cash entries. Crypto rewards and asset-denominated fees
  require a separately verified representation. If Sure cannot preserve a
  required meaning, explain the limitation and obtain approval for any
  approximation. After authorized writes, verify counts, types, fees, and holdings
  against the source at the matching cutoff.

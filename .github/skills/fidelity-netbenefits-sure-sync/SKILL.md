---
name: fidelity-netbenefits-sure-sync
description: 'Capture new Fidelity NetBenefits brokerage activity with Browser and sync it safely to an existing Sure investment account. Use for incremental ESPP, dividends, share deposits, withdrawals, and reconciliation.'
license: Apache-2.0
---

# Sync Fidelity NetBenefits to Sure

Capture Fidelity brokerage activity in the user's existing authenticated browser
and add only proven, not-yet-imported events to the existing Sure brokerage.
Preserve a reusable private ledger and a durable write journal. Invoking this
skill to sync authorizes ordinary in-scope imports; a request only to review or
plan does not authorize writes. Do not create an account or use Sure's CSV
importer unless the user separately requests it.

## Required workflow

1. Invoke the available `browser-use` skill and follow its current instructions,
   including its code-mode reference, tab ownership, origin approvals, and
   sensitive-step handoffs. Reuse an authenticated Fidelity user tab. Use
   **Stock Plan Account → View Activity & orders → Transaction history** as the
   primary brokerage ledger, not the ESPP-only transaction history. See
   [capture and reconciliation](./references/capture-and-reconciliation.md).
2. Locate the existing private Fidelity archive, normalized ledger, staging batch,
   and execution journal. For an existing installation, look in
   `~/Downloads/Fidelity NetBenefits/` and its `Sure API staging/` directory
   first. Read the journal and live Sure state before deciding what is new;
   never execute the historical backfill runner as a recurring sync. If the
   archive or mapping is missing, reconstruct identity and coverage from source
   and live Sure records; hold any event that cannot be distinguished safely.
3. Capture overlapping date windows through today, including pending and
   corrected activity, then reconcile occurrences against prior captures,
   journal entries, and all relevant paginated Sure transactions **and trades**.
   Record source coverage and gaps. Build a reviewable private CSV and a
   source-event-to-Sure-ID manifest before writing; never deduplicate merely on
   date, amount, description, or identical-looking rows.
4. Confirm the intended existing Sure account by name, account type, currency,
   and live account ID; discover the security and verify its identity. Check
   current MCP/API capabilities and permissions rather than assuming a pinned
   version. Map each event and resolve dependencies as described in
   [Sure mapping and execution](./references/sure-mapping-and-execution.md).
   Hold ambiguous, unsupported, or incomplete events instead of guessing.
5. Before each supported write, durably record intent; write serially and read
   back the exact affected record and dependent state. Resume interrupted
   multi-step events from observed state, never by blindly replaying a POST.
   Save noncash lot cost via the supported per-lot editor when needed and
   verify it persists. Link an existing transfer counterpart only when its
   identity is independently supported or the user confirms that specific
   match. Do not invent a counterpart.
6. Reconcile imported events, cash, share quantities, open lots, basis, labels,
   and transfer links against Fidelity; separately assess quote date and FX
   before comparing market values. Update the private ledger and journal with
   verified outcomes and gaps. Report imported, already present, and held
   counts, reconciliation differences, and any uncertain writes. Release
   claimed user tabs without closing them.

## Privacy and access

- Keep statements, captures, identifiers, financial figures, manifests, journal,
  temporary scripts, screenshots, and generated CSVs outside the repository in a
  user-controlled private directory. Use restrictive permissions (directory
  `0700`, files `0600` where supported); retain existing evidence. Do not commit,
  attach, paste into public artifacts, or send financial data to unrelated
  services. Sanitize errors and avoid logging credentials or full payloads.
- Use the user's existing signed-in browser session and supported Sure MCP/API
  or UI. Do not inspect browser cookies, storage, session tokens, or profiles.
  Never ask for secrets in chat or embed them in commands, repository files,
  logs, or the journal. If authentication, a sensitive credential step, CAPTCHA,
  browser permission, or a PDF Save chooser appears, hand the entire step to
  the user. Respect a denied permission; do not bypass it.
- If an API credential is necessary, use an approved existing credential
  mechanism without revealing it. Do not assume a previously shared temporary
  key is still valid. Do not send private account data to third-party tools.

## Gotchas

- **A refreshed quote is not the same as a current market price.** Sure may
  report no quote or use a different quote date/provider from Fidelity.
  Never alter trades, lot costs, cash, or opening balance to force a market
  valuation match. Report the price, currency, timestamp/date, and any gap.
- **Identical-looking lots can be distinct.** Fidelity may show repeated
  deposits on the same day. Preserve occurrence counts and map each to its
  own Sure trade and lot; a trade date or rounded quantity alone is not an ID.
- **A Sure trade POST may not be idempotent.** An interrupted request can
  succeed even without a response. Reconcile journal and live state before
  retrying; stop if multiple or no candidates leave the outcome uncertain.
- **A noncash share deposit is not a cash-funded purchase.** A verified
  zero-cash representation and separately saved per-lot cost are both required;
  never use the aggregate holding cost editor to replace individual lot costs.
- **Payroll funding, dividends, withholding, sweeps, and withdrawals are
  different economic events.** Avoid duplicated income or cash movements;
  do not infer fees, FX rates, tax basis, or missing opening balances.

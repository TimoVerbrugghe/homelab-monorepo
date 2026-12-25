---
name: kbc-sure-reconciliation
description: 'Extract KBC Touch transaction history, reconcile statements with Sure, and prepare or import missing transactions via Sure MCP. Use for KBC checking, savings, or card history and transfer reviews.'
license: Apache-2.0
---

# KBC history to Sure

Use the [reconciliation workflow](./references/workflow.md) to extract KBC
history, compare it with Sure, and, only when requested, import missing
transactions or review transfers. Preparation alone is read-only in Sure.

## Gotchas

- **Treat this repository as public.** Keep statements, financial details,
  account identifiers, journals, tokens, and generated reports in a private
  local directory outside the repository. Never include them in commits, PRs,
  screenshots, logs, or external services.
- **Do not assume the bank exposes a complete history.** Record the actual
  date ranges, missing periods, cutoff, account identity, and export limits.
  Checking/savings searches have previously been limited to ten years; verify
  the current interface and card-specific limits instead of assuming them.
- **Preserve transaction multiplicity.** Identical bank rows can be separate
  genuine transactions. Reconcile one-to-one using stable occurrence identity;
  never deduplicate solely by hash, amount, and date.
- **Sure transfer suggestions are not evidence of a match.** Verify both
  bank entries and counterparties. Date/amount proximity alone is insufficient,
  especially for repeated transactions. Leave ambiguous pairs pending and
  disclose uncertainty; never silently guess or confirm them.
- **Respect the requested scope.** Downloading or preparing statements does
  not authorize account creation, import, changing balances, confirming
  transfers, or deleting data.

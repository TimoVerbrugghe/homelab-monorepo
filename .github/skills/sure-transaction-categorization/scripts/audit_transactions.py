#!/usr/bin/env python3
"""Validate saved Sure transaction reads and audit their categories.

Reads JSON responses saved from the Sure MCP ``get_transactions`` tool (one file
per page) or a combined file containing a ``transactions`` list. It checks page
coverage and unique transaction IDs, then prints counts per category and
direction. It never calls Sure and never writes files.

Example:
    audit_transactions.py ./pages/*.json --groups
"""

import argparse
import collections
import json
import pathlib
import re
import sys

CARD_WORDS = re.compile(
    r"bancontact|maestro|mastercard|visa|debetkaart|card payment|apple pay|google pay|terminal"
)
BANK_WORDS = re.compile(
    r"overschrijving|instantoverschrijving|betalingsopdracht|standing order"
    r"|bestendige opdracht|doorlopende betalingsopdracht|storting"
)
PREPAID_WORDS = re.compile(r"prepaid|pre-paid|lading|ontlading")


def load(paths):
    pages = {}
    combined = []
    skipped = []
    files = []
    for raw in paths:
        path = pathlib.Path(raw)
        files.extend(sorted(path.glob("*.json")) if path.is_dir() else [path])
    for path in files:
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError) as err:
            skipped.append(f"{path.name}: {err}")
            continue
        if not isinstance(data, dict) or not isinstance(data.get("transactions"), list):
            skipped.append(f"{path.name}: no transactions list")
            continue
        if "page" in data and "total_pages" in data:
            page = data["page"]
            if page in pages:
                raise SystemExit(f"error: page {page} appears more than once")
            pages[page] = data
        else:
            combined.append(data)
    return pages, combined, skipped


def validate(pages, combined):
    rows = []
    for data in combined:
        rows.extend(data["transactions"])
    if pages:
        totals = {d.get("total_results") for d in pages.values()}
        page_counts = {d.get("total_pages") for d in pages.values()}
        if len(totals) != 1 or len(page_counts) != 1:
            raise SystemExit("error: files come from different queries (totals differ)")
        total_pages = page_counts.pop()
        missing = sorted(set(range(1, total_pages + 1)) - set(pages))
        if missing:
            raise SystemExit(f"error: missing pages {missing} of {total_pages}")
        for number in sorted(pages):
            rows.extend(pages[number]["transactions"])
        expected = totals.pop()
        if expected is not None and len(rows) != expected:
            raise SystemExit(f"error: {len(rows)} rows read, {expected} advertised")
    ids = [row["id"] for row in rows]
    if len(ids) != len(set(ids)):
        raise SystemExit("error: duplicate transaction IDs")
    return rows


def review_group(row):
    if row.get("transfer_account"):
        return "transfer-account hint"
    if row.get("rail") == "direct_debit":
        return "direct debit"
    text = " ".join(
        str(row.get(key) or "")
        for key in ("clean_name", "name", "notes", "rail", "transfer_account")
    ).lower()
    if "paypal" in text:
        return "PayPal"
    if PREPAID_WORDS.search(text):
        return "prepaid"
    if "revolut" in text:
        return "Revolut"
    if CARD_WORDS.search(text):
        return "card or terminal"
    if BANK_WORDS.search(text):
        return "bank transfer"
    return "other or opaque"


def print_counts(title, counter):
    print(f"\n{title}")
    for key, value in counter.most_common():
        print(f"  {value:6d}  {key}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("paths", nargs="+", help="JSON files or directories")
    parser.add_argument("--category", help="only audit rows in this category name")
    parser.add_argument(
        "--groups",
        action="store_true",
        help="also print the mutually exclusive review queues",
    )
    args = parser.parse_args()

    pages, combined, skipped = load(args.paths)
    for message in skipped:
        print(f"warning: skipped {message}", file=sys.stderr)
    rows = validate(pages, combined)
    print(f"Validated {len(rows)} unique transactions from {len(pages) or len(combined)} source(s).")

    if args.category:
        rows = [row for row in rows if (row.get("category") or "") == args.category]
        print(f"Filtered to category {args.category!r}: {len(rows)} rows.")

    print_counts(
        "Category and direction",
        collections.Counter(
            (row.get("category") or "Uncategorized", row.get("classification")) for row in rows
        ),
    )
    print_counts("Movement kind", collections.Counter(row.get("kind") for row in rows))
    print_counts("Account", collections.Counter(row.get("account") for row in rows))
    expense_as_income = [
        row for row in rows if row.get("category") == "Income" and row.get("classification") == "expense"
    ]
    print(f"\nExpense-direction rows labelled Income: {len(expense_as_income)} (must be 0)")

    if args.groups:
        print_counts(
            "Review queue and direction",
            collections.Counter((review_group(row), row.get("classification")) for row in rows),
        )


if __name__ == "__main__":
    main()

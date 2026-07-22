"""
scanner.py

Dumb and deterministic on purpose. No need to burn LLM calls just to
group rows in a CSV - that's a job for plain old Python.

This is "Agent 1" in the loosest sense: it's the thing that turns raw,
messy transaction data into a clean structure the smarter agents can
actually reason about.
"""

import csv
from collections import defaultdict
from datetime import datetime


def load_transactions(csv_path):
    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    for row in rows:
        row["amount"] = float(row["amount"])
        row["date"] = datetime.strptime(row["date"], "%Y-%m-%d")

    return rows


def find_recurring_charges(rows, min_occurrences=2):
    """
    Group by merchant, keep only merchants that show up more than once.
    A one-off coffee purchase isn't a "subscription" - we don't care about it.
    """
    by_merchant = defaultdict(list)
    for row in rows:
        by_merchant[row["merchant"]].append(row)

    recurring = {}
    for merchant, charges in by_merchant.items():
        if len(charges) >= min_occurrences:
            charges.sort(key=lambda r: r["date"])
            recurring[merchant] = charges

    return recurring


def summarize(recurring_charges):
    """
    Turn the raw rows into a compact summary per merchant that we can hand
    to the Investigator agent. No point sending it 20 raw rows when 4 numbers
    tell the same story.
    """
    summaries = []
    for merchant, charges in recurring_charges.items():
        amounts = [c["amount"] for c in charges]
        summaries.append({
            "merchant": merchant,
            "num_charges": len(charges),
            "first_amount": amounts[0],
            "last_amount": amounts[-1],
            "first_date": charges[0]["date"].strftime("%Y-%m-%d"),
            "last_date": charges[-1]["date"].strftime("%Y-%m-%d"),
            "price_changed": amounts[0] != amounts[-1],
        })
    return summaries


if __name__ == "__main__":
    # quick manual test - `python scanner.py`
    rows = load_transactions("transactions_sample.csv")
    recurring = find_recurring_charges(rows)
    for s in summarize(recurring):
        print(s)

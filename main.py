import scanner
import agents


def run(csv_path="transactions_sample.csv"):
    print("Scanning transactions...\n")
    rows = scanner.load_transactions(csv_path)
    recurring = scanner.find_recurring_charges(rows)
    summaries = scanner.summarize(recurring)

    print(f"Found {len(summaries)} recurring charges. Sending to Investigator...\n")
    flags = agents.investigate(summaries)

    flagged = [f for f in flags if f["flag"] != "ok"]

    print("=" * 60)
    print("AUDIT REPORT")
    print("=" * 60)

    for f in flags:
        status = "OK" if f["flag"] == "ok" else f"FLAGGED ({f['flag']})"
        print(f"\n- {f['merchant']}: {status}")
        print(f"  {f['reason']}")

    if not flagged:
        print("\nNothing flagged. Your subscriptions look boring, in a good way.")
        return

    print("\n" + "=" * 60)
    print(f"DRAFTING ACTIONS FOR {len(flagged)} FLAGGED CHARGE(S)")
    print("=" * 60)

    for f in flagged:
        print(f"\n--- {f['merchant']} ---")
        draft = agents.draft_email(f)
        review = agents.review_draft(draft)

        if review["approved"]:
            print("[Reviewer: approved]\n")
            print(draft)
        else:
            print(f"[Reviewer: NOT approved - {review['notes']}]")
            print("(Draft withheld - would normally kick back to Drafter for a revision)")


if __name__ == "__main__":
    run()

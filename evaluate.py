
import json
from pathlib import Path

from backend.agent import process_ticket


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
EVAL_FILE = BASE_DIR / "eval_tickets.json"

# ==========================================
# LOAD EVALUATION DATASET
# ==========================================

with open(EVAL_FILE, "r", encoding="utf-8") as file:
    dataset = json.load(file)

tickets = dataset["tickets"]


# ==========================================
# EVALUATION COUNTERS
# ==========================================

total = len(tickets)
category_passed = 0
policy_passed = 0
policy_checked = 0
fully_passed = 0

failures = []


# ==========================================
# RUN EVALUATION
# ==========================================

print("\n" + "=" * 65)
print("             TICKETPILOT EVALUATION")
print("=" * 65)

for ticket in tickets:

    ticket_id = ticket["ticket_id"]

    expected_category = ticket["expected_category"]
    expected_policy = ticket.get("expected_policy_source")

    print("\n" + "-" * 65)
    print("Ticket:", ticket_id)
    print("Subject:", ticket["subject"])

    try:

        result = process_ticket(ticket)

        actual_category = result.get("category", "other")

        actual_sources = result.get("policy_sources", [])

        # ----------------------------------
        # CATEGORY CHECK
        # ----------------------------------

        category_ok = actual_category == expected_category

        if category_ok:
            category_passed += 1

        # ----------------------------------
        # POLICY RETRIEVAL CHECK
        # ----------------------------------

        if expected_policy is None:

            policy_ok = True

        else:

            policy_checked += 1

            policy_ok = expected_policy in actual_sources

            if policy_ok:
                policy_passed += 1

        # ----------------------------------
        # OVERALL RESULT
        # ----------------------------------

        ticket_passed = category_ok and policy_ok

        if ticket_passed:
            fully_passed += 1

        else:

            failures.append({
                "ticket_id": ticket_id,
                "expected_category": expected_category,
                "actual_category": actual_category,
                "expected_policy": expected_policy,
                "actual_policy_sources": actual_sources
            })

        print("Expected category:", expected_category)
        print("Actual category:", actual_category)

        print(
            "Category result:",
            "PASS" if category_ok else "FAIL"
        )

        print("Expected policy:", expected_policy)
        print("Retrieved policies:", actual_sources)

        print(
            "Policy result:",
            "PASS" if policy_ok else "FAIL"
        )

        print(
            "Overall result:",
            "PASS" if ticket_passed else "FAIL"
        )

        print("Tools called:", result.get("tools_called", []))

        if result.get("escalate_to_human"):
            print("Human escalation: YES")

    except Exception as error:

        print("ERROR:", error)

        failures.append({
            "ticket_id": ticket_id,
            "error": str(error)
        })


# ==========================================
# CALCULATE ACCURACY
# ==========================================

category_accuracy = (
    category_passed / total * 100
    if total else 0
)

policy_accuracy = (
    policy_passed / policy_checked * 100
    if policy_checked else 100
)

overall_accuracy = (
    fully_passed / total * 100
    if total else 0
)


# ==========================================
# FINAL REPORT
# ==========================================

print("\n" + "=" * 65)
print("                 EVALUATION SUMMARY")
print("=" * 65)

print(f"Total tickets: {total}")
print(f"Category checks passed: {category_passed}/{total}")
print(f"Category accuracy: {category_accuracy:.2f}%")

print(f"Policy checks passed: {policy_passed}/{policy_checked}")
print(f"Policy retrieval accuracy: {policy_accuracy:.2f}%")

print(f"Overall passed: {fully_passed}/{total}")
print(f"Overall accuracy: {overall_accuracy:.2f}%")

print("\nFAILED CASES:")

if failures:

    for failure in failures:
        print(json.dumps(failure, indent=4))

else:

    print("No failures detected.")

print("\n" + "=" * 65)
print("             EVALUATION COMPLETED")
print("=" * 65)

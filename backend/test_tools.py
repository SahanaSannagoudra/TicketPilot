from backend.tools import (
    classify_ticket_category,
    check_refund_eligibility
)

print("CATEGORY TESTS")

print(classify_ticket_category("I want a refund"))
print(classify_ticket_category("My delivery is delayed"))
print(classify_ticket_category("The application keeps crashing"))
print(classify_ticket_category("I have a general question"))

print("\nREFUND TESTS")

print(check_refund_eligibility("ORD1001"))
print(check_refund_eligibility("ORD1002"))
print(check_refund_eligibility("ORD1003"))
print(check_refund_eligibility("ORD9999"))
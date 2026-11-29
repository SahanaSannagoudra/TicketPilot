
import unittest

from backend.tools import (
    classify_ticket_category,
    lookup_order_status,
    check_refund_eligibility
)


class TestTicketPilotTools(unittest.TestCase):

    # 1. Ticket classification tests

    def test_billing_category(self):
        self.assertEqual(
            classify_ticket_category("I want a refund"),
            "billing"
        )

    def test_shipping_category(self):
        self.assertEqual(
            classify_ticket_category("My delivery is delayed"),
            "shipping"
        )

    def test_bug_category(self):
        self.assertEqual(
            classify_ticket_category("The application keeps crashing"),
            "bug"
        )

    def test_other_category(self):
        self.assertEqual(
            classify_ticket_category("I have a general question"),
            "other"
        )

    # 2. Order lookup tests

    def test_valid_order(self):
        result = lookup_order_status("ORD1001")
        self.assertEqual(result["order_id"], "ORD1001")
        self.assertEqual(result["status"], "Shipped")

    def test_invalid_order(self):
        result = lookup_order_status("ORD9999")
        self.assertIn("error", result)

    # 3. Refund eligibility tests

    def test_delivered_order_eligibility(self):
        result = check_refund_eligibility("ORD1003")
        self.assertTrue(result["eligible"])

    def test_undelivered_order_ineligibility(self):
        result = check_refund_eligibility("ORD1002")
        self.assertFalse(result["eligible"])

    def test_unknown_order_eligibility(self):
        result = check_refund_eligibility("ORD9999")
        self.assertFalse(result["eligible"])


if __name__ == "__main__":
    unittest.main()

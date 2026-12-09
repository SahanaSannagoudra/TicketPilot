
import unittest
from unittest.mock import patch, MagicMock
from datetime import date

import backend.agent as agent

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

    @patch("backend.tools.date")
    def test_delivered_order_eligibility(self, mock_date):
        mock_date.today.return_value = date(2026, 11, 25)
        mock_date.fromisoformat = date.fromisoformat

        result = check_refund_eligibility("ORD1003")

        self.assertTrue(result["eligible"])

    @patch("backend.tools.date")
    def test_undelivered_order_ineligibility(self, mock_date):
        mock_date.today.return_value = date(2026, 11, 25)
        mock_date.fromisoformat = date.fromisoformat

        result = check_refund_eligibility("ORD1002")

        self.assertFalse(result["eligible"])

    @patch("backend.tools.date")
    def test_expired_refund_window(self, mock_date):
        mock_date.today.return_value = date(2026, 12, 1)
        mock_date.fromisoformat = date.fromisoformat

        result = check_refund_eligibility("ORD1003")

        self.assertFalse(result["eligible"])
        self.assertEqual(
            result["reason"],
            "Refund window expired"
        )

    def test_unknown_order_eligibility(self):
        result = check_refund_eligibility("ORD9999")
        self.assertFalse(result["eligible"])


class TestAgentSafetyCap(unittest.TestCase):

    @patch("backend.agent.client.interactions.create")
    def test_agent_stops_after_max_tool_rounds(self, mock_create):

        # Simulate Gemini repeatedly requesting a tool
        mock_interaction = MagicMock()
        mock_interaction.id = "test-interaction"
        mock_interaction.output_text = "Test stopped"

        mock_function_call = MagicMock()
        mock_function_call.type = "function_call"
        mock_function_call.name = "classify_ticket_category"
        mock_function_call.arguments = {
            "text": "I need a refund"
        }
        mock_function_call.id = "test-call"

        mock_interaction.steps = [mock_function_call]

        # Every simulated API response requests another tool
        mock_create.return_value = mock_interaction

        with patch.object(agent, "MAX_TOOL_ROUNDS", 5):
            with patch.object(agent, "execute_tool") as mock_execute:

                ticket = {
                    "ticket_id": 999,
                    "subject": "Confusing test ticket",
                    "body": "I need a refund and delivery help.",
                    "customer_email": "test@example.com",
                    "order_id": "ORD1001"
                }

                result = agent.process_ticket(ticket)

        # Verify that the safety cap stops execution
        self.assertEqual(result["tool_rounds"], 5)
        self.assertEqual(len(result["tools_called"]), 5)
        self.assertEqual(mock_execute.call_count, 5)
        self.assertEqual(mock_create.call_count, 6)

class TestPolicySearchTool(unittest.TestCase):

    @patch("backend.agent.search_policy_docs")
    def test_policy_search_returns_results(self, mock_search):

        mock_search.return_value = [
            {
                "text": "Refunds can be requested within 7 days.",
                "source": "refund_policy.txt",
                "chunk_id": 0,
                "score": 0.85
            }
        ]

        result = agent.execute_tool(
            "search_policy_docs",
            {"query": "What is the refund policy?", "top_k": 3}
        )

        self.assertEqual(
            result["query"],
            "What is the refund policy?"
        )
        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(
            result["results"][0]["source"],
            "refund_policy.txt"
        )
        self.assertEqual(
            result["results"][0]["chunk_id"],
            0
        )

    @patch("backend.agent.search_policy_docs")
    def test_policy_search_returns_empty_results(self, mock_search):

        mock_search.return_value = []

        result = agent.execute_tool(
            "search_policy_docs",
            {"query": "Is free international travel available?", "top_k": 3}
        )

        self.assertEqual(result["results"], [])

    @patch("backend.agent.search_policy_docs")
    def test_policy_search_uses_requested_top_k(self, mock_search):

        mock_search.return_value = []

        agent.execute_tool(
            "search_policy_docs",
            {"query": "Shipping policy", "top_k": 2}
        )

        mock_search.assert_called_once_with(
    query="Shipping policy",
    top_k=2
)

if __name__ == "__main__":
    unittest.main()

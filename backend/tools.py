
from datetime import date
import re


ORDERS = {
    "ORD1001": {
        "order_id": "ORD1001",
        "customer": "Rahul",
        "item": "Wireless Mouse",
        "status": "Shipped",
        "expected_delivery": "2026-11-27"
    },
    "ORD1002": {
        "order_id": "ORD1002",
        "customer": "Priya",
        "item": "Keyboard",
        "status": "Processing",
        "expected_delivery": "2026-11-29"
    },
    "ORD1003": {
        "order_id": "ORD1003",
        "customer": "Arun",
        "item": "Headphones",
        "status": "Delivered",
        "expected_delivery": "2026-11-22"
    }
}


def lookup_order_status(order_id: str) -> dict:
    """Retrieve order details using an order ID."""

    order = ORDERS.get(order_id.strip().upper())

    if order:
        return order.copy()

    return {
        "error": "Order not found",
        "order_id": order_id
    }



def classify_ticket_category(text: str) -> str:
    """Classify a support ticket based on keywords."""

    text = text.lower()

    billing_keywords = [
        "refund", "payment", "charged", "invoice",
        "billing", "money"
    ]

    shipping_keywords = [
        "delivery", "tracking", "shipment",
        "delayed", "shipped", "package",
        "missing order", "order status",
        "cannot find my order",
        "unable to locate my order",
        "status cannot be verified",
        "order cannot be verified"
    ]

    bug_keywords = [
        "error", "crash", "crashing",
        "crashes", "not working", "bug",
        "failed", "technical"
    ]

    def contains_keyword(keywords):
        return any(
            re.search(r"\b" + re.escape(word) + r"\b", text)
            for word in keywords
        )

    if contains_keyword(billing_keywords):
        return "billing"

    elif contains_keyword(shipping_keywords):
        return "shipping"

    elif contains_keyword(bug_keywords):
        return "bug"

    return "other"

    def contains_keyword(keywords):
        return any(
            re.search(r"\b" + re.escape(word) + r"\b", text)
            for word in keywords
        )

    if contains_keyword(billing_keywords):
        return "billing"

    elif contains_keyword(shipping_keywords):
        return "shipping"

    elif contains_keyword(bug_keywords):
        return "bug"

    return "other"


def check_refund_eligibility(order_id: str) -> dict:
    """Check eligibility using a mock seven-day refund policy."""

    order = ORDERS.get(order_id.strip().upper())

    if not order:
        return {
            "eligible": False,
            "reason": "Order not found"
        }

    if order["status"].lower() != "delivered":
        return {
            "eligible": False,
            "reason": "Order has not been delivered yet"
        }

    try:
        delivery_date = date.fromisoformat(
            order["expected_delivery"]
        )
    except (ValueError, TypeError):
        return {
            "eligible": False,
            "reason": "Invalid delivery date"
        }

    today = date.today()
    days_since_delivery = (today - delivery_date).days

    if days_since_delivery < 0:
        return {
            "eligible": False,
            "reason": "Delivery date is in the future"
        }

    if days_since_delivery <= 7:
        return {
            "eligible": True,
            "reason": "Order delivered within the last 7 days"
        }

    return {
        "eligible": False,
        "reason": "Refund window expired"
    }

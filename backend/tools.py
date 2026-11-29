
from datetime import date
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
        "expected_delivery": "Delivered on 2026-11-22"
    }
}


def lookup_order_status(order_id: str) -> dict:

    order = ORDERS.get(order_id.upper())

    if order:
        return order

    return {
        "error": "Order not found",
        "order_id": order_id
    }
def classify_ticket_category(text: str) -> str:
    text = text.lower()

    billing_keywords = [
        "refund", "payment", "charged", "invoice",
        "billing", "money"
    ]

    shipping_keywords = [
        "delivery", "tracking", "shipment",
        "delayed", "shipped", "package"
    ]

    bug_keywords = [
        "error", "crash", "not working",
        "bug", "failed", "technical"
    ]

    if any(word in text for word in billing_keywords):
        return "billing"

    elif any(word in text for word in shipping_keywords):
        return "shipping"

    elif any(word in text for word in bug_keywords):
        return "bug"

    else:
        return "other"
def check_refund_eligibility(order_id: str) -> dict:

    order = ORDERS.get(order_id.upper())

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

    delivery_date = date.fromisoformat(
        order["expected_delivery"].replace("Delivered on ", "")
    )

    today = date.today()
    days_since_delivery = (today - delivery_date).days

    if 0 <= days_since_delivery <= 7:
        return {
            "eligible": True,
            "reason": "Order delivered within the last 7 days"
        }

    return {
        "eligible": False,
        "reason": "Refund window expired"
    }
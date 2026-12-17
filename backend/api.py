
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime, timezone
import logging

from backend.agent import process_ticket


# -------------------------------
# Logging configuration
# -------------------------------

logging.basicConfig(
    filename="ticketpilot_api.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


# -------------------------------
# FastAPI application
# -------------------------------

app = FastAPI(
    title="TicketPilot API",
    description="AI-powered support ticket triage API",
    version="1.0.0"
)


# -------------------------------
# Request validation
# -------------------------------

class TicketRequest(BaseModel):

    ticket_id: str = Field(min_length=1)
    subject: str = Field(min_length=1)
    body: str = Field(min_length=1)
    order_id: Optional[str] = None

    @field_validator("ticket_id", "subject", "body")
    @classmethod
    def validate_not_blank(cls, value):

        if not value.strip():
            raise ValueError("This field cannot be empty.")

        return value.strip()


# -------------------------------
# Policy-related ticket detection
# -------------------------------

def is_policy_related(ticket):

    policy_keywords = [
        "refund",
        "return",
        "exchange",
        "warranty",
        "replacement",
        "cancellation",
        "cancel",
        "policy",
        "eligible",
        "eligibility"
    ]

    text = f"{ticket.subject} {ticket.body}".lower()

    return any(keyword in text for keyword in policy_keywords)


# -------------------------------
# Health check endpoint
# -------------------------------

@app.get("/")
def home():

    return {
        "message": "TicketPilot API is running!"
    }


# -------------------------------
# Main triage endpoint
# -------------------------------

@app.post("/triage")
def triage_ticket(ticket: TicketRequest):

    try:

        # Convert request into dictionary
        ticket_data = ticket.model_dump()

        # Process ticket using the AI agent
        result = process_ticket(ticket_data)

        # Extract agent response
        category = result.get("category", "other")
        drafted_reply = result.get(
            "drafted_reply",
            "This ticket requires further review."
        )

        tools_called = result.get("tools_called", [])
        tool_rounds = result.get("tool_rounds", 0)

        # Respect escalation already raised by the agent
        escalate_to_human = result.get(
            "escalate_to_human",
            False
        )

        # Guardrail:
        # Policy-related tickets must use the policy search tool.
        if (
            is_policy_related(ticket)
            and "search_policy_docs" not in tools_called
        ):

            escalate_to_human = True

            drafted_reply = (
                "This ticket requires human support because "
                "the relevant policy could not be verified."
            )

        # Add a clear escalation message when needed
        if escalate_to_human and not (
            is_policy_related(ticket)
            and "search_policy_docs" not in tools_called
        ):

            drafted_reply = (
                "This ticket has been escalated for human review. "
                "Please wait for a support representative."
            )

        # Timestamp for request logging
        timestamp = datetime.now(timezone.utc).isoformat()

        # Log request information
        logger.info(
            "Timestamp: %s | Ticket ID: %s | Category: %s | "
            "Tools called: %s | Escalated: %s",
            timestamp,
            ticket.ticket_id,
            category,
            tools_called,
            escalate_to_human
        )

        # Return API response
        return {
            "ticket_id": ticket.ticket_id,
            "category": category,
            "drafted_reply": drafted_reply,
            "tools_called": tools_called,
            "tool_rounds": tool_rounds,
            "escalate_to_human": escalate_to_human
        }

    except Exception:

        logger.exception(
            "Error while processing ticket: %s",
            ticket.ticket_id
        )

        raise HTTPException(
            status_code=503,
            detail="Ticket processing is temporarily unavailable."
        )

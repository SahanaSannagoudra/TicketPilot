
import os
import json

from pathlib import Path
from datetime import date
from dotenv import load_dotenv
from google import genai

from backend.tools import (
    lookup_order_status,
    classify_ticket_category,
    check_refund_eligibility
)


# ==========================================
# 1. LOAD GEMINI API KEY
# ==========================================

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API key not found in .env")

client = genai.Client(api_key=api_key)

MODEL = "gemini-3.5-flash-lite"
MAX_TOOL_ROUNDS = 5


# ==========================================
# 2. DEFINE TOOLS FOR GEMINI
# ==========================================

tools = [
    {
        "type": "function",
        "name": "classify_ticket_category",
        "description": "Classify a customer support ticket as billing, shipping, bug, or other.",
        "parameters": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Customer ticket subject and message"
                }
            },
            "required": ["text"]
        }
    },
    {
        "type": "function",
        "name": "lookup_order_status",
        "description": "Look up the status and delivery details of an order.",
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Customer order ID"
                }
            },
            "required": ["order_id"]
        }
    },
    {
        "type": "function",
        "name": "check_refund_eligibility",
        "description": "Check refund eligibility only for explicit refund eligibility or refund/return requests. Do not use for duplicate payments or incorrect refund amounts.",
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Customer order ID"
                }
            },
            "required": ["order_id"]
        }
    }
]


# ==========================================
# 3. EXECUTE PYTHON TOOLS
# ==========================================

def execute_tool(name, arguments):

    if name == "classify_ticket_category":
        return classify_ticket_category(arguments["text"])

    elif name == "lookup_order_status":
        return lookup_order_status(arguments["order_id"])

    elif name == "check_refund_eligibility":
        return check_refund_eligibility(arguments["order_id"])

    return {"error": "Unknown tool: " + name}


# ==========================================
# 4. PROCESS ONE CUSTOMER TICKET
# ==========================================

def process_ticket(ticket):

    ticket_text = (
        "Subject: " + ticket["subject"] +
        "\nMessage: " + ticket["body"]
    )

    order_id = ticket.get("order_id")

    today = date.today().isoformat()

    prompt = f"""
You are TicketPilot, an AI customer support ticket triage agent.

Your task is to analyze the customer ticket, use the available
Python tools when necessary, and generate a helpful customer reply.

CURRENT DATE:
{today}

CUSTOMER TICKET:
{ticket_text}

ORDER ID:
{order_id if order_id else "Not provided"}

FOLLOW THESE INSTRUCTIONS:

1. Always call classify_ticket_category first.

2. If an order ID is provided, call lookup_order_status.

3. Call check_refund_eligibility only when the customer explicitly
   asks about refund eligibility or requests a refund/return.

4. Do not call check_refund_eligibility for duplicate payment
   complaints or complaints about an incorrect/partial refund amount.

5. Never claim that a refund has been processed, submitted,
   or approved. The tool only checks eligibility.

6. Never invent order details, warranty information, or company policies.

7. Use a neutral greeting. Do not assume the customer's identity
   from the order database.

8. Before mentioning an expected delivery date, compare it with
   the current date provided above.

9. If the expected delivery date is in the past, clearly state
   that the date has passed. Never describe it as a future estimate.

10. For incorrect or partial refund amounts, explain that the
    support team must verify the transaction details.

11. If information is unavailable, say that it requires
    confirmation from the support team.

12. Give a short, professional customer reply.

13. Include the suggested ticket category in your final response.

Remember: You must process the actual customer ticket above.
Do not simply acknowledge these instructions.

DATE HANDLING:
- If the expected delivery date is earlier than the current date, say it has passed.
- If it equals the current date, say it is today.
- If it is later than the current date, say it is upcoming.

REFUND POLICY:
- Refund eligibility results come from a mock demonstration tool.
- Do not present mock eligibility results as an actual company's policy.
- Explain that the support team must confirm the real refund decision.
"""

    interaction = client.interactions.create(
        model=MODEL,
        input=prompt,
        tools=tools,
        timeout=120
    )

    tools_called = []
    tool_rounds = 0

    # ======================================
    # 5. GEMINI TOOL-CALLING LOOP
    # ======================================

    while True:

        function_calls = [
            step for step in interaction.steps
            if step.type == "function_call"
        ]

        # No more tool calls
        if not function_calls:
            break

        # Maximum tool-call safety limit
        if tool_rounds >= MAX_TOOL_ROUNDS:
            print("WARNING: Maximum tool-call rounds reached.")
            break

        tool_rounds += 1
        function_results = []

        print(f"\nTool-call round: {tool_rounds}")

        for step in function_calls:

            name = step.name
            arguments = step.arguments

            print("Tool requested:", name)
            print("Arguments:", arguments)

            # Execute the Python function
            result = execute_tool(name, arguments)

            tools_called.append(name)

            print("Tool result:", result)

            function_results.append({
                "type": "function_result",
                "name": name,
                "call_id": step.id,
                "result": result
            })

        # Send tool results back to Gemini
        interaction = client.interactions.create(
            model=MODEL,
            previous_interaction_id=interaction.id,
            input=function_results,
            tools=tools,
            timeout=120
        )

    return {
        "category_and_reply": interaction.output_text,
        "tools_called": tools_called,
        "tool_rounds": tool_rounds
    }


# ==========================================
# 6. READ AND PROCESS ALL TICKETS
# ==========================================

def main():

    tickets_path = Path(__file__).with_name("tickets.json")

    with open(tickets_path, "r", encoding="utf-8") as file:
        tickets = json.load(file)

    print("\n" + "=" * 50)
    print("       TICKETPILOT STARTED")
    print("=" * 50)

    for ticket in tickets:

        print("\n" + "=" * 50)
        print("TICKET ID:", ticket["ticket_id"])
        print("SUBJECT:", ticket["subject"])

        try:

            result = process_ticket(ticket)

            print("\nTOOLS CALLED:")
            print(result["tools_called"])

            print("\nTOOL-CALL ROUNDS:")
            print(result["tool_rounds"])

            print("\nFINAL CATEGORY AND REPLY:")
            print(result["category_and_reply"])

        except Exception as error:

            print("Error processing ticket:", error)

    print("\n" + "=" * 50)
    print("       TICKETPILOT FINISHED")
    print("=" * 50)


# ==========================================
# 7. START PROGRAM
# ==========================================

if __name__ == "__main__":
    main()

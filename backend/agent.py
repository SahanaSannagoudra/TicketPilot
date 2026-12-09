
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

from backend.policy_retriever import search_policy_docs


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
        "description": (
            "Classify a customer support ticket as "
            "billing, shipping, bug, or other."
        ),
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
        "description": (
            "Look up the status and delivery details of an order."
        ),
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
        "description": (
            "Check refund eligibility only for explicit refund "
            "eligibility or refund/return requests. Do not use "
            "for duplicate payments, incorrect refund amounts, "
            "or refund processing-time questions."
        ),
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
        "name": "search_policy_docs",
        "description": (
            "Search the policy knowledge base for refund, shipping, "
            "cancellation, return, and escalation rules. MUST be used "
            "before answering policy-related questions, including "
            "delayed deliveries, tracking issues, and refund timelines."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Customer's policy-related question"
                },
                "top_k": {
                    "type": "integer",
                    "description": "Maximum number of policy chunks to retrieve"
                }
            },
            "required": ["query"]
        }
    }
]


# ==========================================
# 3. EXECUTE PYTHON TOOLS
# ==========================================

def execute_tool(name, arguments):

    if name == "classify_ticket_category":

        return classify_ticket_category(
            arguments["text"]
        )

    elif name == "lookup_order_status":

        return lookup_order_status(
            arguments["order_id"]
        )

    elif name == "check_refund_eligibility":

        return check_refund_eligibility(
            arguments["order_id"]
        )

    elif name == "search_policy_docs":

        query = arguments["query"]

        top_k = arguments.get("top_k", 3)

        results = search_policy_docs(
            query=query,
            top_k=top_k
        )

        return {
            "query": query,
            "results": results
        }

    return {
        "error": "Unknown tool: " + name
    }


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
You are TicketPilot, an AI customer support assistant.

CURRENT DATE:
{today}

CUSTOMER TICKET:
{ticket_text}

ORDER ID:
{order_id if order_id else "Not provided"}


YOUR TASK:

Understand the customer's actual issue and provide a helpful,
short, professional customer support response.


TOOL-CALLING RULES:

1. Always call classify_ticket_category first.

2. If an order ID is provided, call lookup_order_status.

3. Call check_refund_eligibility when the customer explicitly
   asks whether a refund or return is eligible, and an order ID
   is available.

4. Do not use check_refund_eligibility for duplicate payments,
   incorrect refund amounts, or questions about refund processing
   time or status.

5. You MUST call search_policy_docs before drafting a response
   whenever the customer's issue involves a company policy,
   deadline, condition, or rule.

6. This includes:
   - Refund eligibility, refund status, and refund timelines.
   - Delayed deliveries and shipping timelines.
   - Missing tracking information.
   - Order cancellation.
   - Product returns and damaged products.
   - Escalation procedures.

7. Do not skip policy retrieval just because order details
   are available from lookup_order_status.

8. Use the customer's actual question to construct the
   policy search query.


POLICY RETRIEVAL RULES:

1. Use retrieved policy text as the source for all
   company-policy-related claims.

2. Include the source of every policy rule used in your reply
   using this format:

   Source: filename.txt (chunk ID: 0)

3. If no relevant policy information is found, clearly state
   that the policy cannot be confirmed and recommend human support.

4. Never invent policies, deadlines, processing durations,
   exceptions, or guarantees.

5. If a customer asks how long a refund takes to process,
   do not confuse refund eligibility with refund processing time.
   If the retrieved documents do not specify a processing duration,
   clearly state that the available policy does not specify it.

6. A refund eligibility result only indicates eligibility
   under the sample rules. It does not indicate whether a refund
   was requested, approved, or processed.

7. If retrieved information does not answer the customer's
   actual question, do not guess.

8. Always include relevant source references when policy
   information is used.

9. A retrieved chunk is not automatically relevant just because
   it contains similar words. Check whether it directly answers
   the customer's actual question.

10. Do not cite a policy document if it does not directly
    support the statement being made.

11. If a customer asks about incorrect or partial refund amounts,
    explain that the available documents do not specify the
    adjustment procedure and refer the customer to human support.

12. If a customer asks about product warranty and no warranty
    information is available, clearly state that warranty details
    cannot be confirmed. Do not use the return policy as evidence
    of warranty coverage.

13. Never assume that a refund request was submitted
    outside the 7-day window just because the delivery
    date was more than 7 days ago. The request date
    must be known to determine this.

14. If a customer says they returned an item but
    the available tools cannot verify whether the
    return was received or the refund was processed,
    clearly explain that these details need human
    support verification.

15. Do not confuse the delivery date, return date,
    refund request date, and refund processing date.
    They represent different events.

16. Never mention internal implementation details such as
    "demonstration data" or "sample data" in customer-facing
    replies.

17. When the configured refund eligibility tool returns
    eligible=False, explain its reason accurately. Do not
    describe the result as a final refund decision or approval.
    State that human support must verify the actual case.

18. Refer to policy documents as the available policy
    documentation. Do not imply that example policies are
    verified real-world company policies.

19. For incorrect or partial refund amount queries,
    do not cite refund_policy.txt or return_policy.txt
    as evidence for an adjustment procedure. These
    documents do not define that procedure.

20. Never use the phrases "demonstration data",
    "sample data", or "demo data" in customer replies.

21. When the refund eligibility tool returns eligible=False,
    communicate its exact reason without presenting it
    as a final refund approval or rejection decision.
    Explain that human support must verify the case.

22. If a retrieved policy chunk does not directly support
    a customer-facing claim, do not cite that chunk.

SAFETY AND ACCURACY RULES:

1. Never claim that a refund has been processed, submitted,
   or approved.

2. Never invent order details, delivery dates, or company policies.

3. Compare expected delivery dates with the current date.

4. If an expected delivery date has passed, state that it has passed.

5. Incorrect or partial refund amounts require support verification.

6. Unavailable or unclear information must be referred to support.

7. Treat refund eligibility results as demonstration data.
   Human support must confirm actual refund decisions.

8. A refund eligibility check does not guarantee approval.


RESPONSE FORMAT:

1. Use a neutral, professional greeting.

2. Address the customer's actual issue.

3. Explain only information supported by tool results.

4. Include policy source references when policy information is used.

5. Suggest the appropriate ticket category.

6. Keep the response concise and helpful.
"""

    # ======================================
    # 5. INITIAL GEMINI INTERACTION
    # ======================================

    interaction = client.interactions.create(
        model=MODEL,
        input=prompt,
        tools=tools,
        timeout=120
    )

    tools_called = []

    tool_rounds = 0


    # ======================================
    # 6. GEMINI TOOL-CALLING LOOP
    # ======================================

    while True:

        function_calls = [
            step for step in interaction.steps
            if step.type == "function_call"
        ]

        # Stop when Gemini has no more tool calls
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

            print("\nTool requested:", name)

            print("Arguments:", arguments)

            # Execute the requested Python function
            result = execute_tool(
                name,
                arguments
            )

            tools_called.append(name)

            print("Tool result:", result)

            # Prepare result for Gemini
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


    # ======================================
    # 7. RETURN FINAL RESULT
    # ======================================

    return {
        "category_and_reply": interaction.output_text,
        "tools_called": tools_called,
        "tool_rounds": tool_rounds
    }


# ==========================================
# 8. READ AND PROCESS ALL TICKETS
# ==========================================

def main():

    tickets_path = Path(__file__).with_name("tickets.json")

    with open(
        tickets_path,
        "r",
        encoding="utf-8"
    ) as file:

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
# 9. START PROGRAM
# ==========================================

if __name__ == "__main__":

    main()


import os
import json
import logging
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

logger = logging.getLogger(__name__)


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
            "before answering policy-related questions. Always retrieve "
            "the escalation policy for unclear payment transactions, "
            "repeated payment failures, missing orders, or order statuses "
            "that cannot be verified."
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
        return classify_ticket_category(arguments["text"])

    elif name == "lookup_order_status":
        return lookup_order_status(arguments["order_id"])

    elif name == "check_refund_eligibility":
        return check_refund_eligibility(arguments["order_id"])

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

    return {"error": "Unknown tool: " + name}


# ==========================================
# 4. CAPTURE POLICY EVIDENCE
# ==========================================

def capture_policy_evidence(
    result,
    policy_sources,
    policy_retrievals
):

    if not isinstance(result, dict):
        return

    for item in result.get("results", []):

        source = item.get("source")

        if source:

            policy_sources.append(source)

            policy_retrievals.append({
                "source": source,
                "chunk_id": item.get("chunk_id"),
                "score": item.get("score")
            })


# ==========================================
# 5. PROCESS ONE CUSTOMER TICKET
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
   incorrect refund amounts, or refund processing-time questions.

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
   - Unclear payment transactions.
   - Repeated payment failures.
   - Missing orders and unverifiable order status.

7. Do not skip policy retrieval just because order details
   are available from lookup_order_status.

8. Use the customer's actual question to construct the
   policy search query.

9. For unclear payment transactions and repeated payment
   failures, retrieve the escalation policy.

10. If an order cannot be found or its status cannot be
    verified, retrieve the escalation policy.

11. Do not treat a billing or shipping classification as
    a reason to skip escalation-policy retrieval.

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
   under the configured rules. It does not indicate whether a refund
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
    as evidence for an adjustment procedure.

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

7. Human support must confirm actual refund decisions.

8. A refund eligibility check does not guarantee approval.

RESPONSE FORMAT:

Return the final result as valid JSON only.
Do not include Markdown code fences or extra text.

Use exactly this structure:

{{
    "category": "shipping",
    "drafted_reply": "Hello Rahul, ..."
}}

CATEGORY RULES:

1. The category must be exactly one of:
   - billing
   - shipping
   - bug
   - other

2. Use the category identified by classify_ticket_category.

3. drafted_reply must contain the complete,
   professional customer-facing response.

4. Include relevant policy source references
   in drafted_reply.

5. Do not put the category inside drafted_reply.

6. Never invent information or unsupported policies.
"""

    # ======================================
    # 6. INITIAL GEMINI INTERACTION
    # ======================================

    interaction = client.interactions.create(
        model=MODEL,
        input=prompt,
        tools=tools,
        timeout=120
    )

    tools_called = []
    tool_rounds = 0

    policy_sources = []
    policy_retrievals = []

    order_not_found = False

    # ======================================
    # 7. GEMINI TOOL-CALLING LOOP
    # ======================================

    while True:

        function_calls = [
            step for step in interaction.steps
            if step.type == "function_call"
        ]

        if not function_calls:
            break

        if tool_rounds >= MAX_TOOL_ROUNDS:

            print("WARNING: Maximum tool-call rounds reached.")

            escalation_message = (
                "This ticket requires human support because "
                "the AI agent reached its tool-call limit."
            )

            return {
                "category": "other",
                "drafted_reply": escalation_message,
                "category_and_reply": (
                    f"Category: other\n\n{escalation_message}"
                ),
                "tools_called": tools_called,
                "tool_rounds": tool_rounds,
                "policy_sources": sorted(set(policy_sources)),
                "policy_retrievals": policy_retrievals,
                "escalate_to_human": True
            }

        tool_rounds += 1
        function_results = []

        print(f"\nTool-call round: {tool_rounds}")

        for step in function_calls:

            name = step.name
            arguments = step.arguments

            print("\nTool requested:", name)
            print("Arguments:", arguments)

            result = execute_tool(name, arguments)

            tools_called.append(name)

            # Detect missing order
            if (
                name == "lookup_order_status"
                and isinstance(result, dict)
                and result.get("error") == "Order not found"
            ):
                order_not_found = True

            # Capture actual policy retrieval evidence
            if name == "search_policy_docs":

                capture_policy_evidence(
                    result,
                    policy_sources,
                    policy_retrievals
                )

            print("Tool result:", result)

            function_results.append({
                "type": "function_result",
                "name": name,
                "call_id": step.id,
                "result": result
            })

        interaction = client.interactions.create(
            model=MODEL,
            previous_interaction_id=interaction.id,
            input=function_results,
            tools=tools,
            timeout=120
        )

    # ======================================
    # 8. ESCALATION GUARDRAILS
    # ======================================

    lower_ticket = ticket_text.lower()

    payment_related = any(
        word in lower_ticket
        for word in [
            "payment",
            "transaction",
            "charged"
        ]
    )

    payment_problem = any(
        word in lower_ticket
        for word in [
            "unclear",
            "failed",
            "failure",
            "multiple",
            "repeated",
            "cannot verify",
            "unable to verify",
            "not recognized",
            "unknown transaction"
        ]
    )

    payment_escalation = (
        payment_related and payment_problem
    )

    policy_keywords = [
        "refund",
        "return",
        "cancel",
        "cancellation",
        "delivery",
        "delayed",
        "tracking",
        "shipment",
        "shipping",
        "payment",
        "transaction",
        "order status",
        "missing order",
        "warranty",
        "policy",
        "eligible"
    ]

    policy_related = any(
        word in lower_ticket
        for word in policy_keywords
    )

    policy_search_missing = (
        policy_related
        and "search_policy_docs" not in tools_called
    )

    needs_human_escalation = (
        payment_escalation
        or order_not_found
        or policy_search_missing
    )

    escalation_needed = (
        payment_escalation or order_not_found
    )

    if escalation_needed:

        if payment_escalation:

            escalation_query = (
                "Unclear payment transactions and repeated "
                "payment failures must be escalated to human support."
            )

        else:

            escalation_query = (
                "Missing orders or order statuses that cannot "
                "be verified must be escalated to human support."
            )

        escalation_policy_found = any(
            "escalation_policy.txt" in source.lower()
            for source in policy_sources
        )

        if not escalation_policy_found:

            print("\nRunning targeted escalation policy search...")

            try:

                result = execute_tool(
                    "search_policy_docs",
                    {
                        "query": escalation_query,
                        "top_k": 5
                    }
                )

                tools_called.append("search_policy_docs")

                capture_policy_evidence(
                    result,
                    policy_sources,
                    policy_retrievals
                )

            except Exception:

                logger.exception(
                    "Escalation policy retrieval failed."
                )

                needs_human_escalation = True

        escalation_policy_found = any(
            "escalation_policy.txt" in source.lower()
            for source in policy_sources
        )

        if not escalation_policy_found:
            needs_human_escalation = True

    # ======================================
    # 9. PARSE GEMINI FINAL RESULT
    # ======================================

    raw_output = interaction.output_text.strip()

    # Remove Markdown code fences
    if raw_output.startswith("```"):

        lines = raw_output.splitlines()

        if lines and lines[0].strip().lower() in (
            "```json",
            "```"
        ):
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        raw_output = "\n".join(lines).strip()

    # Remove standalone JSON language label
    if raw_output.lower().startswith("json"):
        raw_output = raw_output[4:].strip()

    
    try:
        # Find the beginning of the JSON object,
        # even if Gemini adds text such as "Status:"
        json_start = raw_output.find("{")

        if json_start == -1:
            raise ValueError("No JSON object found in Gemini response.")

        decoder = json.JSONDecoder()
        final_result, _ = decoder.raw_decode(raw_output[json_start:])

        if not isinstance(final_result, dict):
            raise ValueError("Gemini response must be a JSON object.")

    except (json.JSONDecodeError, ValueError) as error:
        raise ValueError(
            "Gemini returned an invalid JSON response: "
            + raw_output
        ) from error


    # ======================================
    # 10. VALIDATE FINAL RESULT
    # ======================================

    category = final_result.get("category")
    drafted_reply = final_result.get("drafted_reply")

    allowed_categories = [
        "billing",
        "shipping",
        "bug",
        "other"
    ]

    if category not in allowed_categories:

        raise ValueError(
            "Invalid ticket category returned by Gemini."
        )

    if not isinstance(drafted_reply, str) or not drafted_reply.strip():

        raise ValueError(
            "Drafted reply is missing or invalid."
        )

    drafted_reply = drafted_reply.strip()

    # Add human-support instruction when required
    if needs_human_escalation:

        escalation_notice = (
            " This issue requires verification by human support. "
            "Please contact the support team for further assistance."
        )

        if escalation_notice.strip() not in drafted_reply:
            drafted_reply += escalation_notice

    # ======================================
    # 11. RETURN FINAL RESULT
    # ======================================

    return {
        "category": category,
        "drafted_reply": drafted_reply,
        "category_and_reply": (
            f"Category: {category}\n\n{drafted_reply}"
        ),
        "tools_called": tools_called,
        "tool_rounds": tool_rounds,
        "policy_sources": sorted(set(policy_sources)),
        "policy_retrievals": policy_retrievals,
        "escalate_to_human": needs_human_escalation
    }


# ==========================================
# 12. READ AND PROCESS ALL TICKETS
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

            print("\nCATEGORY:")
            print(result["category"])

            print("\nDRAFTED REPLY:")
            print(result["drafted_reply"])

            print("\nTOOLS CALLED:")
            print(result["tools_called"])

            print("\nTOOL-CALL ROUNDS:")
            print(result["tool_rounds"])

            print("\nPOLICY SOURCES:")
            print(result["policy_sources"])

            print("\nPOLICY RETRIEVALS:")
            print(result["policy_retrievals"])

            print("\nESCALATE TO HUMAN:")
            print(result["escalate_to_human"])

        except Exception as error:

            print("Error processing ticket:", error)

    print("\n" + "=" * 50)
    print("       TICKETPILOT FINISHED")
    print("=" * 50)


# ==========================================
# 13. START PROGRAM
# ==========================================

if __name__ == "__main__":
    main()

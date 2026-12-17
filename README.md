
# TicketPilot – AI-Powered Support Ticket Triage Agent

## Project Overview

TicketPilot is an AI-powered customer support ticket triage agent built using Python and Google's Gemini API.

It automatically classifies customer support tickets, retrieves order information, checks mock refund eligibility, searches policy documents, and generates policy-grounded responses.

The project combines **LLM Tool Calling, Retrieval-Augmented Generation (RAG), and FastAPI** to provide an end-to-end ticket triage system.

## Problem Statement

Customer support teams receive large numbers of tickets related to refunds, delayed deliveries, payment issues, technical errors, and general enquiries.

Manually reviewing tickets, finding relevant policies, and preparing consistent responses takes time.

TicketPilot aims to simplify this process through an AI agent that understands customer issues, selects relevant tools, retrieves information from policy documents, and generates appropriate responses.

## Key Features

- Automatic ticket classification: billing, shipping, bug, and other.
- Order status lookup using order IDs.
- Mock refund eligibility checking.
- Gemini-powered multi-tool calling.
- RAG-based policy retrieval using semantic similarity.
- Policy-grounded responses with source references.
- Embedding caching for efficient retrieval.
- FastAPI REST API with a POST `/triage` endpoint.
- Input validation and exception handling.
- Evaluation dataset containing 10 test tickets.
- Automated evaluation of category classification and policy retrieval.
- Human-support escalation guardrails.
- Request logging with timestamps, ticket IDs, categories, and tools called.
- Unit testing.
- Maximum tool-call safety limit.

## Technologies Used

- Python
- Google Gemini API
- Google Gen AI SDK
- FastAPI
- Uvicorn
- Sentence Transformers
- all-MiniLM-L6-v2
- NumPy
- Retrieval-Augmented Generation (RAG)
- Embeddings and Cosine Similarity
- Function Calling / Tool Calling
- JSON
- python-dotenv
- unittest

## Project Structure

```text
TicketPilot-Week2/
│
├── backend/
│   ├── __init__.py
│   ├── agent.py
│   ├── api.py
│   ├── main.py
│   ├── tools.py
│   ├── test_tools.py
│   ├── policy_retriever.py
│   ├── tickets.json
│   └── policy_docs/
│       ├── refund_policy.txt
│       ├── shipping_policy.txt
│       ├── cancellation_policy.txt
│       ├── escalation_policy.txt
│       └── return_policy.txt
│
├── eval_tickets.json
├── evaluate.py
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

Runtime files such as `policy_cache.json` and `ticketpilot_api.log` are generated locally.

## How the AI Agent Works

1. The agent receives a customer support ticket.
2. Gemini analyzes the ticket and selects the appropriate tools.
3. The classification tool identifies the ticket category.
4. Order lookup retrieves available order information.
5. Refund eligibility is checked when required.
6. The policy retriever searches relevant policy documents.
7. Retrieved information is provided to Gemini.
8. Gemini generates a customer-friendly response.
9. Supporting policy filenames and chunk IDs are included where applicable.
10. Guardrails identify cases that require human support.

## RAG Implementation

TicketPilot uses Retrieval-Augmented Generation to ground responses in policy documents.

### Document Preparation

Five policy documents are maintained in `backend/policy_docs/`:

- Refund Policy
- Shipping Policy
- Cancellation Policy
- Escalation Policy
- Return Policy

### Text Chunking

Policy documents are divided into smaller text chunks for retrieval.

### Embedding Generation

The `all-MiniLM-L6-v2` sentence-transformer model converts text chunks into numerical embeddings.

### Embedding Cache

SHA-256 hashes identify document chunks. Existing embeddings are reused when document content remains unchanged.

### Semantic Search

1. A customer query is converted into an embedding.
2. Cosine similarity is calculated against stored policy embeddings.
3. Relevant policy chunks are retrieved.
4. Retrieved information is passed to Gemini.

### Source References

The agent records policy filenames and chunk IDs to identify the retrieved information used in its responses.

## API Documentation

TicketPilot provides a REST API using FastAPI.

### Start the API Server

From the project root, activate the virtual environment and run:

```bash
python -m uvicorn backend.api:app --reload
```

The API runs at:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### Available Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API health check |
| POST | `/triage` | Process a customer support ticket |

### Example Request

```json
{
  "ticket_id": "FINAL001",
  "subject": "I want to cancel my order",
  "body": "Please check whether my order ORD1002 has been dispatched.",
  "order_id": "ORD1002"
}
```

### Example Response

```json
{
  "ticket_id": "FINAL001",
  "category": "other",
  "drafted_reply": "Customer support response...",
  "tools_called": [
    "classify_ticket_category",
    "lookup_order_status",
    "search_policy_docs"
  ],
  "tool_rounds": 1,
  "escalate_to_human": false
}
```

The actual response contains the generated customer reply.

### Input Validation

The API rejects empty ticket subjects and message bodies.

Agent execution is wrapped in exception handling to prevent an individual request error from crashing the server.

## Evaluation

The project includes `eval_tickets.json`, containing 10 evaluation tickets with expected categories and expected policy topics where applicable.

Run the evaluation:

```bash
python evaluate.py
```

The evaluation checks:

- Ticket category classification.
- Retrieval of expected policy documents.
- Pass/fail status for each ticket.
- Category accuracy.
- Policy retrieval accuracy.
- Overall evaluation accuracy.

## Guardrails and Human Escalation

TicketPilot includes basic rule-based escalation guardrails.

Cases identified for human review include:

- Unclear payment transactions.
- Repeated payment failures.
- Orders that cannot be found.
- Policy-related tickets where policy retrieval was skipped.
- Situations where the agent reaches its maximum tool-call limit.

The system also avoids inventing unsupported policy information.

These are rule-based safeguards, not a trained confidence-scoring model.

## Request Logging

API requests are recorded in `ticketpilot_api.log`.

The log includes:

- Timestamp
- Ticket ID
- Predicted category
- Tools called
- Escalation status

This provides a basic record of API processing activity.

## Testing

Run the unit tests:

```bash
python -m unittest backend.test_tools -v
```

The project includes 14 unit tests covering:

- Ticket category classification.
- Order status lookup.
- Valid and invalid order IDs.
- Refund eligibility.
- Delivered and undelivered orders.
- Refund window validation.
- Maximum tool-call safety limit.
- Policy search results.
- Empty retrieval results.
- Configurable top-k retrieval.

The latest unit-test run completed successfully: **14 tests passed.**

## Installation and Setup

### Prerequisites

- Python 3.10 or later
- Google Gemini API key
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/SahanaSannagoudra/TicketPilot.git
cd TicketPilot-Week2
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

### 3. Activate the Environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Configure the API Key

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_api_key_here
```

Never commit `.env` or share your API key.

## Running the Project

Run the AI agent:

```bash
python -m backend.agent
```

Run the API:

```bash
python -m uvicorn backend.api:app --reload
```

Run the unit tests:

```bash
python -m unittest backend.test_tools -v
```

Run the evaluation:

```bash
python evaluate.py
```

## Limitations

- Order records are mock demonstration data.
- Policy documents are synthetic examples.
- Refund eligibility checks do not approve or process actual refunds.
- The agent depends on Gemini API availability.
- Rule-based escalation does not use a trained confidence model.
- Generated responses should be reviewed by human support before real-world use.

## Future Improvements

- Integrate a real customer support database.
- Develop a web-based ticket management dashboard.
- Support PDF policy uploads.
- Improve retrieval relevance and evaluation.
- Add conversation history and ticket tracking.
- Introduce human-agent review and approval workflows.

## Author

**Sahana Sannagoudra**

GitHub: https://github.com/SahanaSannagoudra

## Project Purpose

Built as part of the SkillMe AI Engineer Internship to explore AI agents, tool calling, semantic search, Retrieval-Augmented Generation, API development, evaluation, and guardrails.

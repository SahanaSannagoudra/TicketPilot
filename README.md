# TicketPilot – AI-Powered Support Ticket Triage Agent

## Project Overview

TicketPilot is an AI-powered customer support ticket triage agent built using Python and Google's Gemini API.

The system processes customer support tickets, identifies their categories, retrieves relevant order information, checks mock refund eligibility when required, searches policy documents, and generates policy-grounded customer support responses.

TicketPilot combines **LLM Tool Calling and Retrieval-Augmented Generation (RAG)** to make responses more informative and reliable.

## Problem Statement

Customer support teams receive large numbers of tickets related to refunds, delayed deliveries, payment issues, technical errors, and general enquiries.

Manually reviewing tickets, finding relevant policies, and preparing consistent responses takes time.

TicketPilot aims to simplify this process using an AI agent that understands customer issues, selects relevant tools, retrieves information from policy documents, and generates appropriate responses.

## Key Features

- **Automatic Ticket Classification:** Classifies tickets into billing, shipping, bug, and other categories.
- **Order Status Lookup:** Retrieves order information using an order ID.
- **Refund Eligibility Check:** Performs a mock refund eligibility check using demonstration order data.
- **Multi-Tool Calling:** Allows Gemini to decide which Python tools are needed.
- **RAG-Based Policy Retrieval:** Searches policy documents using semantic similarity.
- **Policy-Grounded Responses:** Uses retrieved policy information when generating customer replies.
- **Source References:** Includes policy filenames and chunk IDs to identify supporting information.
- **Unknown Policy Handling:** Avoids inventing policy rules when relevant information is unavailable.
- **Embedding Cache:** Stores document embeddings and reuses them to avoid unnecessary regeneration.
- **Batch Ticket Processing:** Processes 10 sample support tickets.
- **Tool-Call Safety Limit:** Restricts the number of tool-calling rounds.
- **Unit Testing:** Includes tests for classification, order lookup, refund eligibility, and policy retrieval.

## Technologies Used

- Python
- Google Gemini API
- Google Gen AI SDK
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
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

The generated `policy_cache.json` is stored inside the backend directory at runtime and excluded from Git.

## How the AI Agent Works

1. The agent reads customer support tickets from `tickets.json`.
2. Each ticket is sent to Gemini with instructions and available tool definitions.
3. Gemini requests the ticket classification tool.
4. Based on the ticket content, Gemini decides whether order lookup or refund eligibility checking is required.
5. When a policy-related question is asked, Gemini calls the policy retrieval tool.
6. The retriever searches the policy documents and returns the most relevant chunks.
7. Python executes the requested tools and sends their results back to Gemini.
8. Gemini uses the available information to generate a customer-friendly response.
9. The agent includes supporting policy source references where applicable.
10. If the required information is unavailable, the agent refers the issue to human support instead of inventing an answer.

## RAG Implementation

TicketPilot uses Retrieval-Augmented Generation (RAG) to provide responses grounded in policy documents.

### 1. Document Preparation

Five policy documents are maintained in `backend/policy_docs/`:

- Refund Policy
- Shipping Policy
- Cancellation Policy
- Escalation Policy
- Return Policy

### 2. Text Chunking

The documents are divided into smaller, manageable text chunks to improve retrieval.

### 3. Embedding Generation

The `all-MiniLM-L6-v2` sentence-transformer model converts each text chunk into a numerical embedding.

### 4. Embedding Cache

SHA-256 hashes are used to identify document chunks. Existing embeddings are reused when the corresponding document content has not changed.

This avoids regenerating embeddings unnecessarily.

### 5. Semantic Search

When a policy-related query arrives:

- The query is converted into an embedding.
- Cosine similarity is calculated against stored policy embeddings.
- The most relevant chunks are retrieved.
- Results below the configured similarity threshold are excluded.

### 6. Policy-Grounded Response Generation

The retrieved policy information is provided to Gemini through a callable tool.

Gemini uses relevant retrieved information to generate responses and identify supporting source documents.

## Sample Demonstrations

The project includes 10 sample customer support tickets covering:

| Ticket | Scenario |
|---|---|
| 1 | Refund not received |
| 2 | Delivery delayed |
| 3 | Payment deducted twice |
| 4 | Application crashing |
| 5 | Order tracking problem |
| 6 | Wrong refund amount |
| 7 | Login error |
| 8 | Order processing |
| 9 | Product warranty enquiry |
| 10 | Refund and delivery issue |

These demonstrate ticket classification, order lookup, policy retrieval, human-support escalation, and policy-grounded response generation.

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

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Configure the API Key

Create a `.env` file in the project root directory:

```env
GEMINI_API_KEY=your_api_key_here
```

Do not commit the `.env` file or share your API key.

## Running the Project

Run the AI support agent:

```bash
python -m backend.agent
```

Run the policy retriever independently:

```bash
python -m backend.policy_retriever
```

Run the unit tests:

```bash
python -m unittest backend.test_tools -v
```

## Testing

The project includes 14 unit tests covering:

- Ticket category classification
- Order status lookup
- Valid and invalid order IDs
- Refund eligibility
- Delivered and undelivered orders
- Refund window validation
- Maximum tool-call safety limit
- Policy search results
- Empty retrieval results
- Configurable top-k retrieval

Latest test result: **14 tests passed.**

## Important Note

The policy documents and order records included in this project are synthetic demonstration data created for learning and development.

They do not represent verified policies or actual customer records from a real company.

Refund eligibility checks are demonstrations and do not approve or process actual refunds.

## Future Improvements

- Integrate a real customer support database.
- Add a web-based dashboard for ticket management.
- Support PDF policy document uploads.
- Improve retrieval relevance and evaluation.
- Add conversation history and ticket tracking.
- Introduce human-agent review and approval workflows.

## Author

**Sahana Sannagoudra**

GitHub: https://github.com/SahanaSannagoudra

## Project Purpose

Built as part of the SkillMe AI Engineer Internship to explore AI agents, tool calling, semantic search, and Retrieval-Augmented Generation.
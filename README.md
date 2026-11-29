# TicketPilot – AI-Powered Support Ticket Triage Agent

## Project Overview

TicketPilot is an AI-powered customer support ticket triage agent built using Python and Google's Gemini API.

The system processes customer support tickets, identifies their categories, retrieves relevant order information, checks mock refund eligibility when required, and generates appropriate customer support responses.

Unlike a basic chatbot that responds to one customer query, TicketPilot uses multiple Python tools to automate different stages of the support ticket handling process.

## Problem Statement

Customer support teams often receive large numbers of tickets related to refunds, delayed deliveries, payment issues, technical errors, and general enquiries.

Manually reviewing and categorizing every ticket takes time.

TicketPilot aims to simplify this process using an AI agent that understands customer issues, selects relevant tools, retrieves information, and generates structured responses.

## Key Features

- **Automatic Ticket Classification:** Classifies tickets into billing, shipping, bug, and other categories.
- **Order Status Lookup:** Retrieves order information using an order ID.
- **Refund Eligibility Check:** Performs a mock refund eligibility check based on a demonstration policy.
- **Multi-Tool Calling:** Allows Gemini to decide which Python tools are needed.
- **AI-Generated Responses:** Generates professional customer support replies.
- **Batch Ticket Processing:** Processes 10 sample support tickets.
- **Tool-Call Safety Limit:** Restricts the number of tool-calling rounds.
- **Secure API Configuration:** Uses environment variables to protect API credentials.

## Technologies Used

- Python
- Google Gemini API
- Google Gen AI SDK
- Function Calling / Tool Calling
- JSON
- python-dotenv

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
│   └── tickets.json
│
├── .env                 # Local API credentials (not committed)
├── .gitignore
├── requirements.txt
└── README.md
```

## How the AI Agent Works

1. The agent reads customer support tickets from `tickets.json`.
2. Each ticket is sent to Gemini with instructions and available tool definitions.
3. Gemini requests the ticket classification tool.
4. Based on the ticket content, Gemini decides whether order lookup is required.
5. For relevant refund requests, Gemini can also request the refund eligibility tool.
6. Python executes the requested functions and returns their results to Gemini.
7. Gemini uses the retrieved information to generate a customer-friendly
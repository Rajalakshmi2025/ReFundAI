# 📦 ReFundAI – E-Commerce Return & Refund Decision Agent

<p align="center">

**Smart Returns. Trusted Decisions.**

An AI-powered return and refund decision agent built with LangGraph, MCP, Ollama, SQLite, Streamlit and Langfuse.

![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python)
![LangGraph](https://img.shields.io/badge/LangGraph-Gatekeeper-1C3C3C)
![Ollama](https://img.shields.io/badge/Ollama-Qwen3%3A4b-black?logo=ollama)
![MCP](https://img.shields.io/badge/MCP-SQLite%20%2B%20FastMCP-purple)
![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?logo=streamlit)
![Langfuse](https://img.shields.io/badge/Langfuse-Observability-blue)
![Evaluation](https://img.shields.io/badge/Evaluation-15%2F15%20%7C%20100%25-success)

</p>

---

## 1. Project Overview

**Project:** ReFundAI  
**Track:** Agent Projects  
**Topic:** E-Commerce Return & Refund Decision Agent  
**Orchestration Pattern:** Gatekeeper / Policy-Routing Graph  
**LLM:** Ollama – `qwen3:4b`  
**Database:** SQLite  
**Agent Framework:** LangGraph  
**Tool Integration:** SQLite MCP Server and Custom FastMCP Server  
**User Interface:** Streamlit  
**Observability:** Langfuse  

ReFundAI is an intelligent return and refund decision agent that automates the initial review of customer return requests.

It retrieves order information, interprets customer messages, checks predefined return policies and generates one of two outcomes:

- **APPROVED:** The request satisfies the automatic approval rules.
- **ESCALATED:** The request requires human review.

The most important design principle is that **the LLM does not make the final refund decision**. A deterministic Python policy engine acts as the gatekeeper.

## 2. Problem Statement

E-commerce businesses receive numerous return and refund requests every day.

Manually checking every request can be time-consuming. Automatically approving every request using an LLM can also be risky because refund decisions involve money, order status and business policies.

ReFundAI addresses this problem through a controlled AI-agent workflow.

The system:

1. Extracts the order ID and customer request.
2. Retrieves order information from the SQLite database.
3. Verifies the request against deterministic return policies.
4. Routes the request to automatic approval or human escalation.
5. Records the decision in the database and generates a customer-facing response.

This approach combines natural-language understanding with predictable, rule-based decision-making.

## 3. System Architecture

### Gatekeeper / Policy-Routing Graph

```mermaid
flowchart TD
    A([Customer Request]) --> B[Extract Order ID and Reason]
    B --> C[Lookup Order]
    C --> D[SQLite MCP Server]
    D --> E[Verify Return Policy]
    E --> F[FastMCP Policy Tool]
    F --> G{Eligible?}
    G -->|Yes| H[Auto Approve]
    G -->|No| I[Human Escalation]
    H --> J[Log Ticket Decision]
    I --> J
    J --> K[Generate Customer Response]
    K --> L([END])

    style G fill:#6A11CB,color:#fff
    style H fill:#168B55,color:#fff
    style I fill:#D99A20,color:#fff
```

### Workflow Explanation

**1. Extract**

- Identifies the order ID from the customer's message.
- Uses Qwen3:4b to interpret and summarise the return reason.
- Uses a regular expression to identify valid order IDs.

**2. Lookup**

- Retrieves order information from SQLite.
- Uses the official SQLite MCP server's `read_query` tool.
- Fetches relevant order details for policy verification.

**3. Verify**

- Calls the custom FastMCP tool `verify_return_policy`.
- Applies deterministic Python rules.
- Produces an eligibility result and an explanation.

**4. Route**

- If eligible, the graph selects `auto_approve`.
- Otherwise, it selects `human_escalate`.
- The decision is made through Python routing logic, not an LLM-generated decision.

**5. Respond**

- Records the decision through `log_ticket_decision`.
- Generates a customer-facing response.
- Uses a fallback response if LLM response generation fails.

## 4. MCP Tools

ReFundAI uses three tools, within the four-tool project limit.

| Tool | Server | Purpose |
|---|---|---|
| `read_query` | SQLite MCP | Retrieves order information |
| `verify_return_policy` | Custom FastMCP | Checks return eligibility |
| `log_ticket_decision` | Custom FastMCP | Records the decision and updates order status |

### Why MCP?

Model Context Protocol provides a standard way for the agent application to communicate with external tools and services.

In ReFundAI, MCP connects the LangGraph workflow to the order database and custom policy functions.

## 5. Return Policy Engine

The policy engine is implemented in `src/agent/policy.py`.

It uses deterministic Python logic instead of relying on an LLM to decide whether a refund is eligible.

### Return Window Configuration

| Product Category | Return Window |
|---|---:|
| Fashion | 30 days |
| Home | 15 days |
| Electronics | 10 days |
| Grocery | Non-returnable |
| Digital | Non-returnable |

### Automatic Approval Rules

A request can be automatically approved only when:

1. The order exists.
2. The order has been delivered.
3. The order has not already been refunded.
4. The product category is returnable.
5. The request is within the applicable return window.
6. The order amount does not exceed ₹10,000.

Requests that fail these checks are escalated for human review.

**Important:** The policy engine uses a fixed reference date of 1 December 2026 to make evaluation results reproducible. It is not a live production-date calculation.

## 6. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core application and policy logic |
| LangGraph | Agent orchestration |
| LangChain | LLM integration |
| Ollama | Local model execution |
| Qwen3:4b | Customer-message interpretation and response generation |
| SQLite | Order and ticket database |
| MCP | Tool integration |
| FastMCP | Custom policy and ticket tools |
| Streamlit | Customer-facing web interface |
| Langfuse | Agent observability and tracing |

## 7. Evaluation Results

ReFundAI was tested using a dataset of **15 seeded order scenarios**.

The evaluation checks two important aspects:

1. **Decision accuracy:** Whether the agent selects the expected approved or escalated decision.
2. **Database state accuracy:** Whether the corresponding database state matches the expected result.

### Evaluation Summary

| Metric | Result |
|---|---:|
| Total Test Cases | 15 |
| Correct Decisions | 15/15 |
| Decision Accuracy | 100% |
| Correct Database States | 15/15 |
| Database State Accuracy | 100% |
| Failed Cases | 0 |

### Run Evaluation

```bash
python -m eval.run_eval --no-llm --no-langfuse
```

The above command runs the deterministic evaluation without invoking the LLM or Langfuse.

### Evaluation Evidence

Screenshots are available in `docs/evidence/`.

- `evaluation_15_of_15.png` – Evaluation results.
- `langfuse_trace.png` – Langfuse trace evidence.

## 8. Observability – Langfuse

Langfuse is integrated to monitor agent execution and inspect workflow traces.

Each application request can be observed through its execution trace.

The integration records information associated with the agent run, including:

- Agent execution and workflow steps.
- LLM interactions.
- MCP tool calls.
- Session information.
- Decision score (`approved` or `escalated`).

Langfuse helps inspect the agent's behaviour and understand how a customer request moves through the workflow.

## 9. Running the Project

### Prerequisites

- Python 3.11 or later.
- Ollama installed.
- Qwen3:4b model downloaded.
- Langfuse account and API credentials for tracing.

### Step 1 – Clone the Repository

```bash
git clone https://github.com/Rajalakshmi2025/ReFundAI.git
cd ReFundAI
```

### Step 2 – Download the Model

```bash
ollama pull qwen3:4b
```

### Step 3 – Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it in Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 4 – Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 5 – Configure Environment Variables

Create a `.env` file using the example:

```powershell
copy .env.example .env
```

Configure the required Ollama and Langfuse settings in `.env`.

**Never upload your `.env` file or API keys to GitHub.**

### Step 6 – Initialize the Database

```bash
python data/seed_db.py
```

### Step 7 – Run the Streamlit Application

```bash
python -m streamlit run src/web_app.py
```

Open the local application:

`http://localhost:8501`

For additional Windows setup instructions, refer to `SETUP.md`.

## 10. Project Structure

```text
ReFundAI/
│
├── data/
│   ├── __init__.py
│   ├── seed_db.py
│   └── sample_queries.json
│
├── docs/
│   ├── evidence/
│   │   ├── evaluation_15_of_15.png
│   │   └── langfuse_trace.png
│   └── langfuse_traces/
│
├── eval/
│   ├── __init__.py
│   ├── dataset.json
│   ├── run_eval.py
│   └── failure_case.md
│
├── src/
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── graph.py
│   │   ├── mcp_server.py
│   │   └── policy.py
│   │
│   ├── __init__.py
│   ├── app.py
│   ├── web_app.py
│   ├── config.py
│   └── prompts.py
│
├── .env.example
├── .gitignore
├── README.md
├── SETUP.md
├── HOW_IT_WORKS.md
└── requirements.txt
```

## 11. Design Decisions

### Why use deterministic policy rules?

Refund decisions involve money. An LLM can misunderstand dates, amounts or business rules. A deterministic policy engine makes the final eligibility check predictable and testable.

### Why use LangGraph?

LangGraph provides a structured workflow with clearly defined nodes and conditional routing. This makes the agent's execution easier to understand and control.

### Why use MCP?

MCP allows the agent to interact with the database and custom tools through a standard tool interface.

### Why use Langfuse?

Langfuse provides visibility into agent execution, helping with debugging, monitoring and evaluation.

## 12. Limitations and Future Improvements

ReFundAI is a prototype built with sample order data.

Possible future improvements include:

- Integration with a real e-commerce database.
- A dedicated human-review dashboard.
- Additional return-policy configurations.
- More extensive automated unit and integration tests.
- Enhanced order and customer validation.
- Deployment as a publicly accessible application.

## 13. Demo Video

**Project:** ReFundAI – E-Commerce Return & Refund Decision Agent

**Demo Video Link:** Add the accessible Google Drive or video link after recording.

The demonstration will cover:

1. Project overview and architecture.
2. Streamlit customer interface.
3. Automatic approval example.
4. Human escalation example.
5. Evaluation results.
6. Langfuse execution trace.

## 14. Repository

**GitHub:** https://github.com/Rajalakshmi2025/ReFundAI

---

<p align="center">

**ReFundAI – Smart Returns. Trusted Decisions.**  
*An intelligent, policy-driven approach to e-commerce returns and refunds.*

</p>

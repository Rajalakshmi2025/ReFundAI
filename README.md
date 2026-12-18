# 📦 ReFundAI – E-Commerce Return & Refund Decision Agent

**Smart Returns. Trusted Decisions.**

**Selected Track:** Agent  
**Topic:** E-Commerce Return & Refund Decision Agent  
**Orchestration Pattern:** Gatekeeper / Policy-Routing Graph  
**Framework:** LangGraph  
**LLM:** Ollama `qwen3:4b`  
**Recursion Limit:** `6`  
**Database:** SQLite  
**Tool Integration:** SQLite MCP + Custom FastMCP Server  
**Observability:** Langfuse  

**GitHub Repository:** https://github.com/Rajalakshmi2025/ReFundAI  
**Demo Video:** [Add your Google Drive video link here](https://drive.google.com/file/d/1R1GA8Bkk9AAgGothJ344b4xW4yqNN0f1/view?usp=drive_link)

---

## 1. Problem Statement

Online stores receive many return and refund requests every day. Some requests are straightforward, while others require additional verification.

Manually reviewing every request can be time-consuming. Automatically approving every request can also create financial risks.

ReFundAI is an AI-powered return and refund decision agent that helps automate this process.

The system:

- Extracts the order ID and understands the customer's request.
- Retrieves order information from a SQLite database.
- Checks the request against predefined return policies.
- Automatically approves eligible requests.
- Escalates uncertain or ineligible requests for human review.
- Records the final decision in the database.
- Tracks the workflow through Langfuse.

**Important design principle:** The LLM helps understand customer messages, but deterministic Python policy logic controls the final decision. The system does not let the LLM independently approve refunds.

## 2. How It Works

### Architecture

```mermaid
flowchart TD
    A[Customer Return Request] --> B[Extract Order ID and Reason]
    B --> C[SQLite MCP: read_query]
    C --> D[Retrieve Order Details]
    D --> E[FastMCP: verify_return_policy]
    E --> F{Policy Decision}
    F -->|Eligible| G[Auto Approve]
    F -->|Needs Review| H[Human Escalation]
    G --> I[FastMCP: log_ticket_decision]
    H --> I
    I --> J[Update Database]
    J --> K[Generate Customer Response]
    K --> L[End]
    B -.-> M[Langfuse Tracing]
    E -.-> M
    I -.-> M
```

### Workflow Explanation

| Step | Component | Responsibility |
|---|---|---|
| 1 | Extract | Identifies the order ID and customer request |
| 2 | Lookup | Retrieves order information through SQLite MCP |
| 3 | Verify | Checks return eligibility using deterministic policy rules |
| 4 | Route | Selects automatic approval or human escalation |
| 5 | Log | Records the decision and updates the database |
| 6 | Respond | Generates the final customer-facing response |

### Orchestration Pattern: Gatekeeper / Policy-Routing Graph

The LangGraph workflow follows a controlled sequence:

`extract → lookup → verify → auto_approve / human_escalate → respond`

The graph uses conditional routing.

- **Auto Approval:** Used when the order satisfies the return policy.
- **Human Escalation:** Used when the request does not satisfy the policy or requires further review.

This makes the workflow predictable, traceable, and easier to evaluate.

## 3. MCP Tool Integration

The project integrates three tools using MCP.

| Tool | Server | Purpose |
|---|---|---|
| `read_query` | Official SQLite MCP server | Retrieves order information |
| `verify_return_policy` | Custom FastMCP server | Performs deterministic policy verification |
| `log_ticket_decision` | Custom FastMCP server | Records the decision and updates the order status |

### Why MCP?

Model Context Protocol provides a standard way for the agent to communicate with external tools.

Instead of putting every operation inside the LLM, ReFundAI uses dedicated tools for database access, policy verification, and decision logging.

The policy verification tool is particularly important because refund eligibility is determined by fixed application logic rather than an unpredictable LLM response.

## 4. Decision-Making Logic

ReFundAI separates language understanding from business decision-making.

**LLM responsibility**

- Understands the customer's free-text return explanation.
- Helps interpret different ways of describing a problem.
- Supports the response-generation process.

**Python policy engine responsibility**

- Checks order information.
- Evaluates return eligibility.
- Applies business rules.
- Determines whether the request should be approved or escalated.

The final decision is controlled by deterministic policy logic.

### Decision Routing

| Condition | System action |
|---|---|
| Request satisfies the return policy | Auto approve |
| Request does not satisfy the policy | Human escalation |
| Order cannot be verified | Human escalation |
| Request needs additional review | Human escalation |

The system is designed to avoid unsafe automatic approvals.

## 5. Customer Interface

ReFundAI includes a Streamlit-based customer-facing interface.

The interface allows customers to:

1. Enter their order ID.
2. Select a return reason.
3. Provide additional information if needed.
4. Submit their return request.
5. View the decision and its explanation.

### Decision Results

**Approved**

The customer receives an approval message explaining that the return request has been accepted.

**Under Review**

The customer receives a message indicating that the request requires further review.

The interface displays the decision, reason, and case reference so the customer can understand the outcome.

## 6. Database Integration

SQLite is used to store order information and decision records.

The database supports:

- Order lookup.
- Return-status tracking.
- Ticket creation.
- Decision logging.

The SQLite MCP server provides the order lookup tool, while the custom FastMCP server handles policy verification and decision logging.

This separation keeps database retrieval, policy evaluation, and decision recording as distinct responsibilities.

## 7. Langfuse Observability

Langfuse is integrated to monitor and inspect agent execution.

Each request can be traced through the workflow, helping identify how the system processes a return request.

The observability setup supports:

- Session-based tracing.
- Approval and escalation tags.
- Workflow execution visibility.
- Tool execution monitoring.
- Inspection of inputs and outputs.

### Why Langfuse?

Langfuse makes it easier to understand what happens inside an agent.

Instead of looking only at the final customer response, the developer can inspect the intermediate workflow steps and identify where a problem occurs.

Screenshots of the Langfuse traces are included in:

`docs/langfuse_traces/`

## 8. Evaluation

The project includes an evaluation dataset containing 15 sample order scenarios.

The evaluation checks two important aspects:

1. **Decision Accuracy:** Whether the system selects the expected approval or escalation decision.
2. **Database State Accuracy:** Whether the database records the expected decision correctly.

### Evaluation Command

```bash
python -m eval.run_eval --no-llm --no-langfuse
```

### Evaluation Results

| Metric | Result |
|---|---:|
| Total test cases | 15 |
| Correct decisions | 15/15 |
| Decision accuracy | 100% |
| Correct database states | 15/15 |
| Database state accuracy | 100% |

<details>
<summary>Evaluation interpretation</summary>

All 15 deterministic policy-evaluation cases passed.

This confirms that the tested policy decisions and corresponding database updates matched the expected results.

**Note:** This command runs the evaluation without LLM generation and without Langfuse. It validates the deterministic decision and database-state logic, not live LLM response quality.

</details>

The evaluation output is available in the terminal when the command is executed.

## 9. Failure Case and Improvement

During development, an issue was identified in order ID extraction.

### Original limitation

The initial regular expression accepted only order IDs containing a hyphen:

```python
ORDER_ID_RE = re.compile(r"\bORD-\d{4}\b", re.IGNORECASE)
```

This did not support customer inputs such as:

- `ORD1001`
- `ORD 1001`

### Fix implemented

The extraction pattern was updated:

```python
ORDER_ID_RE = re.compile(r"\bORD[-\s]?(\d{4})\b", re.IGNORECASE)
```

The extracted ID is normalised into the standard database format:

```python
order_id = f"ORD-{match.group(1)}" if match else None
```

### Verification

| Customer input | Normalised order ID |
|---|---|
| ORD-1001 | ORD-1001 |
| ORD1001 | ORD-1001 |
| ORD 1001 | ORD-1001 |

All three extraction-format tests passed.

An actual application test was also performed:

**Input:**

`Please refund ORD1001, wrong size`

**Observed result:**

- Extracted order ID: ORD-1001
- Decision: APPROVED
- Ticket created successfully
- Policy result returned
- Customer response generated

This improvement makes the system more tolerant of different customer input formats.

Detailed documentation: `eval/failure_case.md`

## 10. Technology Stack

| Technology | Usage |
|---|---|
| Python | Main programming language |
| LangGraph | Agent orchestration |
| Ollama | Local LLM execution |
| Qwen3:4B | Language understanding and response generation |
| SQLite | Order and ticket database |
| MCP | Standardised tool communication |
| FastMCP | Custom policy and logging tools |
| Streamlit | Customer-facing interface |
| Langfuse | Agent observability |
| Git & GitHub | Version control and project hosting |

## 11. Project Structure

```text
ReFundAI/
│
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
│
├── data/
│   └── seed_db.py
│
├── src/
│   ├── app.py
│   ├── web_app.py
│   ├── config.py
│   ├── prompts.py
│   │
│   └── agent/
│       ├── graph.py
│       ├── policy.py
│       └── mcp_server.py
│
├── eval/
│   ├── dataset.json
│   ├── run_eval.py
│   └── failure_case.md
│
└── docs/
    ├── evidence/
    │   ├── Front end.png
    │   └── evaluation_15_of_15.png
    │
    └── langfuse_traces/
        └── langfuse_trace.png
```

*The structure above highlights the main project files. Check the actual repository for any additional files.*

## 12. Installation and Execution

### Prerequisites

- Python 3.11 or later
- Git
- Ollama
- Qwen3:4B model

### Step 1: Clone the repository

```bash
git clone https://github.com/Rajalakshmi2025/ReFundAI.git
cd ReFundAI
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows Git Bash:

```bash
source .venv/Scripts/activate
```

### Step 3: Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 4: Download the model

```bash
ollama pull qwen3:4b
```

### Step 5: Configure environment variables

Copy the example environment file:

```bash
cp .env.example .env
```

Add your local Ollama and Langfuse configuration to `.env`.

**Important:** Never upload `.env` or private API keys to GitHub.

### Step 6: Initialise the database

Run the database setup command documented in the project:

```bash
python -m data.seed_db
```

### Step 7: Run the application

```bash
python -m streamlit run src/web_app.py
```

Open the local Streamlit URL displayed in the terminal.

*Use the actual database initialisation command from your repository if the seed script is located elsewhere.*

## 13. Design Decisions

### Why deterministic policy rules?

Refund decisions involve money and customer trust. A small language model can help interpret natural language, but it should not independently decide financial eligibility.

Deterministic rules make decisions repeatable, testable, and explainable.

### Why LangGraph?

LangGraph provides a structured workflow with defined nodes and conditional routing.

This makes the agent easier to understand and control than an unrestricted tool-calling loop.

### Why MCP?

MCP separates the agent from the tools it uses. Database access, policy verification, and ticket logging can be managed through dedicated tool interfaces.

### Why human escalation?

Not every return request should be automatically approved. Escalation provides a safer path for uncertain or ineligible cases.

### Why Langfuse?

Observability is important when building AI agents. Langfuse helps inspect execution traces, tool interactions, and model behaviour.

## 14. Limitations and Future Improvements

### Current Limitations

- The project uses sample order data rather than a live e-commerce database.
- The policy engine follows the configured sample business rules.
- LLM generation can take time when running locally on CPU hardware.
- Human escalation is represented through the application's decision and ticket-recording workflow, not a full external human-support platform.
- The current evaluation validates deterministic decisions and database state; it does not establish production-level reliability.

### Possible Future Improvements

- Integrate a real e-commerce order management system.
- Add authentication and customer accounts.
- Build a human-review dashboard.
- Add automated tests for additional failure scenarios.
- Improve response-generation latency.
- Deploy the application for public access.

## 15. Screenshots and Evidence

Project evidence is displayed below.

### 15.1 Customer Interface

The Streamlit interface allows customers to submit return requests and view the decision, explanation, and case reference.

![ReFundAI Customer Interface](docs/evidence/Front%20end.png)

### 15.2 Evaluation Results

The deterministic evaluation achieved 15/15 correct decisions and 15/15 correct database states.

![ReFundAI Evaluation Results](docs/evidence/evaluation_15_of_15.png)

### 15.3 Langfuse Observability

Langfuse traces provide visibility into agent execution and decision-related activity.

![ReFundAI Langfuse Trace](docs/langfuse_traces/langfuse_trace.png)

## 16. Submission Checklist

- [x] Project track and orchestration pattern identified.
- [x] LangGraph gatekeeper workflow implemented.
- [x] Qwen3:4B local model integration.
- [x] SQLite database integration.
- [x] Official SQLite MCP tool integration.
- [x] Custom FastMCP server.
- [x] Three MCP tools integrated.
- [x] Deterministic return-policy verification.
- [x] Automatic approval and human-escalation routing.
- [x] Decision logging and database updates.
- [x] Streamlit customer interface.
- [x] Langfuse observability integration.
- [x] 15-case deterministic evaluation.
- [x] 15/15 decision accuracy.
- [x] 15/15 database-state accuracy.
- [x] Failure case documented.
- [x] GitHub repository created.
- [x] Screenshots and evidence added.
- [ ] Demo video link added.
- [ ] Final submission link and files verified.

---

## Conclusion

ReFundAI demonstrates how an AI agent can combine language understanding, structured workflows, external tools, deterministic business rules, and observability to solve a practical e-commerce problem.

The project focuses on building an agent that is not only capable of understanding customer requests but also makes controlled, explainable decisions.

**Smart Returns. Trusted Decisions.**

# ReFundAI – E-Commerce Return & Refund Decision Agent

**Smart Returns. Trusted Decisions.**

## 1. Project Overview

- **Track:** Agent
- **Topic:** E-Commerce Return & Refund Decision Agent
- **Orchestration:** LangGraph – Gatekeeper / Policy-Routing Graph
- **Local LLM:** Ollama – `qwen3:4b`
- **Database:** SQLite
- **MCP:** SQLite MCP Server + Custom FastMCP Server
- **Observability:** Langfuse

## 2. Problem Statement

E-commerce support teams spend significant time handling routine return and refund requests.

ReFundAI automates the initial review process by extracting customer request details, retrieving order information, and checking requests against deterministic return policies.

The system either:
- **Approves** eligible return requests automatically.
- **Escalates** requests that require human review.

The final refund decision is governed by predefined policy rules, not by the LLM.

## 3. System Architecture

Customer Request → Extract → Lookup Order → Verify Policy → Route Decision → Respond

The LangGraph workflow contains:

1. **Extract:** Identifies the order ID and return reason.
2. **Lookup:** Retrieves order information through the SQLite MCP server.
3. **Verify:** Applies deterministic return-policy rules using FastMCP.
4. **Route:** Selects automatic approval or human escalation.
5. **Respond:** Returns the decision and logs the ticket.

## 4. Technologies Used

- Python
- LangGraph
- LangChain
- Ollama (Qwen3:4b)
- SQLite
- Model Context Protocol (MCP)
- FastMCP
- Streamlit
- Langfuse

## 5. Evaluation Results

The project was evaluated using 15 seeded test cases.

| Metric | Result |
|---|---:|
| Decision Accuracy | 15/15 (100%) |
| Database State Accuracy | 15/15 (100%) |
| Total Test Cases | 15 |
| Failed Cases | 0 |

Evaluation command:

```bash
python -m eval.run_eval --no-llm --no-langfuse
```

### Evaluation Evidence

Screenshots are available in `docs/evidence/`.

- `evaluation_15_of_15.png`
- `langfuse_trace.png`

## 6. Observability – Langfuse

Langfuse is used to monitor agent execution and capture traces.

The project includes trace evidence from the Langfuse dashboard.

## 7. Running the Project

Refer to **SETUP.md** for detailed Windows setup instructions.

Basic commands:

```bash
ollama pull qwen3:4b
python -m venv .venv
pip install -r requirements.txt
python data/seed_db.py
python -m streamlit run src/web_app.py
```

Configure the required environment variables in `.env` before running the application.

## 8. Demo Video

**Demo Video Link:** Add your Google Drive or other accessible video link here.

## 9. Project Structure

```text
data/                 Database and seed data
docs/evidence/        Evaluation and Langfuse screenshots
eval/                 Evaluation dataset and scripts
src/agent/            LangGraph workflow and MCP tools
src/web_app.py        Streamlit user interface
src/app.py            Command-line application
src/config.py         Model and Langfuse configuration
src/prompts.py        LLM prompts
README.md             Project overview
SETUP.md              Setup instructions
HOW_IT_WORKS.md       Architecture walkthrough
requirements.txt      Project dependencies
```

---

**ReFundAI – Smart Returns. Trusted Decisions.**

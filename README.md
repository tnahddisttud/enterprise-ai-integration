# Enterprise Integration for AI Apps — 30-Min Hands-On

Chapter-by-chapter beginner-friendly Python examples showing how to safely integrate **REST**, **GraphQL**, and **SOAP** enterprise APIs into a **LangChain + Groq** AI agent.

> **Prerequisite:** Start the three toy APIs from the companion `ecommerce-toy-apis` repo first (`docker compose up --build`).

---

## 30-Minute Classroom Pacing Guide

| Time | Chapter | File | What Students Learn |
|---|---|---|---|
| 00–05 min | Setup | `.env`, `pyproject.toml` | Start toy APIs, sync `uv` environment, verify Groq key |
| 05–10 min | Chapter 1 | `ch01_rest_orders.py` | Call REST API (`httpx`), strip PII & bloated ERP fields with Pydantic |
| 10–15 min | Chapter 2 | `ch02_graphql_catalog.py` | Call GraphQL using allowlisted queries + catch `errors[]` inside HTTP `200 OK` |
| 15–20 min | Chapter 3 | `ch03_soap_refunds.py` | Call SOAP/WSDL via `zeep` + WS-Security, catch `ResultCd="E"`, convert cents -> USD, test `ClientRef` idempotency |
| 20–25 min | Chapter 4 | `ch04_langchain_tools.py` | Wrap all integrations into typed `@tool`s and test them directly without an LLM |
| 25–30 min | Chapter 5 | `ch05_ecommerce_agent.py` | Connect the tools to `ChatGroq` via LangChain `create_agent` and run live multi-API queries |

---

## Setup

### 1. Install `uv` (if not already installed)

Follow the [uv installation guide](https://docs.astral.sh/uv/getting-started/installation/).

### 2. Sync dependencies and create `.venv`

```bash
uv sync
```

### 3. Add your Groq API key (needed for Chapter 5)

```bash
# Windows (PowerShell)
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Edit `.env` and paste your `GROQ_API_KEY` from [console.groq.com/keys](https://console.groq.com/keys).

---

## Run Chapter by Chapter

```bash
uv run ch01_rest_orders.py
uv run ch02_graphql_catalog.py
uv run ch03_soap_refunds.py
uv run ch04_langchain_tools.py
uv run ch05_ecommerce_agent.py
```

## Example Prompts to Try in Chapter 5

- `"Check order ORD-1001, tell me the customer's loyalty tier, and whether that item is in stock."`
- `"How much refund can I get for order ORD-1001?"`
- `"Can I get a refund for order ORD-1003?"`
- `"Please process a refund for ORD-1002 because the package arrived late."`

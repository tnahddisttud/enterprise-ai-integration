"""Chapter 5: Building the Enterprise Support Agent with LangChain + Groq.

Combines our REST, GraphQL, and SOAP tools behind a single LangChain agent
powered by Groq (`ChatGroq` + `create_agent`).
"""

import os
import sys

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_groq import ChatGroq

from ch04_langchain_tools import ALL_ECOMMERCE_TOOLS

load_dotenv()

SYSTEM_PROMPT = (
    "You are a helpful e-commerce customer support agent. "
    "Always verify facts using your tools before answering. "
    "When a tool returns ok=False, clearly explain the reason to the user without retrying non-retryable errors. "
    "Never invent order amounts, stock counts, or refund eligibility."
)


def build_agent():
    """Create the LangChain agent backed by Groq and our enterprise tools."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "gsk_your_groq_api_key_here":
        raise RuntimeError(
            "Missing GROQ_API_KEY. Copy .env.example to .env and add your Groq API key."
        )

    model_name = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    llm = ChatGroq(model=model_name, temperature=0)

    return create_agent(
        model=llm,
        tools=ALL_ECOMMERCE_TOOLS,
        system_prompt=SYSTEM_PROMPT,
    )


def ask_agent(agent, question: str) -> str:
    """Send a question to the agent, print which tools ran, and return the reply."""
    print(f"\nUser: {question}")
    result = agent.invoke({"messages": [{"role": "user", "content": question}]})

    # Show students which tools the agent chose across REST, GraphQL, and SOAP
    called_tools = []
    for msg in result["messages"]:
        for tc in getattr(msg, "tool_calls", None) or []:
            called_tools.append(f"{tc['name']}({tc['args']})")

    if called_tools:
        print("Tools called:")
        for call in called_tools:
            print(f"  - {call}")

    answer = result["messages"][-1].content
    print(f"Agent: {answer}")
    return answer


if __name__ == "__main__":
    agent = build_agent()

    # Demo 1: Chains REST (lookup_order) + GraphQL (get_customer_tier, check_product_stock)
    ask_agent(
        agent,
        "Check order ORD-1001, tell me the customer's loyalty tier, and whether that item is currently in stock.",
    )

    # Demo 2: Calls SOAP QuoteRefund (verifies $129.99, NOT $12,999!)
    ask_agent(agent, "How much refund can I get for order ORD-1001?")

    # Demo 3: Calls SOAP QuoteRefund on non-refundable order (ResultCd='E' handled cleanly)
    ask_agent(agent, "Can I get a refund for order ORD-1003?")

    # Optional interactive mode when running in a live classroom terminal
    if sys.stdin.isatty():
        print("\n--- Interactive Mode (press Enter on an empty line to exit) ---")
        while True:
            user_q = input("\nAsk the agent: ").strip()
            if not user_q:
                break
            ask_agent(agent, user_q)

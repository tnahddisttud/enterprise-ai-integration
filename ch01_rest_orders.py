"""Chapter 1: Integrating with a REST API safely.

Enterprise Reality:
- Legacy REST APIs often return bloated JSON with internal fields, PII
  (SSN, phone, address), and numbers encoded as strings ("129.99").
- Never pass raw API JSON straight into an LLM prompt!
- Always project & validate the response with a small Pydantic model first.
"""

import json
import os
from typing import Any

import httpx
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

ORDERS_REST_URL = os.getenv("ORDERS_REST_URL", "http://localhost:8001")


class SafeOrderSummary(BaseModel):
    """Only the clean, non-PII fields the AI agent actually needs."""

    order_id: str
    customer_id: str
    sku: str
    item_name: str
    status: str
    total_usd: float
    refundable: bool


def fetch_raw_order(order_id: str) -> dict[str, Any]:
    """Call the toy REST API and return the raw JSON dictionary."""
    url = f"{ORDERS_REST_URL}/orders/{order_id.strip().upper()}"
    response = httpx.get(url, timeout=5.0)
    response.raise_for_status()
    return response.json()


def get_clean_order(order_id: str) -> dict[str, Any]:
    """Fetch an order and return a safe, redacted summary (or structured error)."""
    try:
        raw = fetch_raw_order(order_id)
    except httpx.HTTPStatusError as exc:
        return {
            "ok": False,
            "code": f"HTTP_{exc.response.status_code}",
            "message": f"Order '{order_id}' could not be retrieved.",
            "retryable": exc.response.status_code >= 500,
        }
    except httpx.RequestError as exc:
        return {
            "ok": False,
            "code": "CONNECTION_ERROR",
            "message": f"Could not reach REST API: {exc}",
            "retryable": True,
        }

    # Project raw payload into a tiny, typed Pydantic model (drops PII & bloat)
    clean = SafeOrderSummary(
        order_id=raw["order_id"],
        customer_id=raw["customer_id"],
        sku=raw["sku"],
        item_name=raw["item_name"],
        status=raw["status"],
        total_usd=float(raw["total_amount"]),  # Convert legacy string -> float
        refundable=raw["refundable"],
    )
    return {"ok": True, "order": clean.model_dump()}


if __name__ == "__main__":
    print("=== 1. Raw Bloated REST Response (DO NOT send to LLM!) ===")
    raw_payload = fetch_raw_order("ORD-1001")
    print(f"Keys returned: {len(raw_payload)}")
    print(json.dumps(raw_payload, indent=2))

    print("\n=== 2. Clean Projected Output (Safe for LLM!) ===")
    clean_result = get_clean_order("ORD-1001")
    print(json.dumps(clean_result, indent=2))

    print("\n=== 3. Missing Order Handling (HTTP 404) ===")
    missing_result = get_clean_order("ORD-9999")
    print(json.dumps(missing_result, indent=2))

"""Chapter 2: Integrating with a GraphQL API safely.

Enterprise Reality:
- Never let an LLM write raw GraphQL queries (risk of depth bombs or leaks).
- Instead, use fixed, allowlisted queries and pass only typed variables.
- GraphQL returns HTTP 200 OK even when an operation fails! You MUST check
  the `errors` array in the JSON body.
"""

import json
import os
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

CATALOG_GRAPHQL_URL = os.getenv("CATALOG_GRAPHQL_URL", "http://localhost:8002/graphql")

# Allowlisted, static GraphQL queries (LLM only supplies the variables)
PRODUCT_QUERY = """
query GetProduct($sku: String!) {
  product(sku: $sku) {
    sku
    name
    priceUsd
    inStock
    stockQty
    warehouse
  }
}
"""

CUSTOMER_QUERY = """
query GetCustomer($customerId: String!) {
  customer(customerId: $customerId) {
    customerId
    name
    tier
    loyaltyPoints
    recentOrderIds
  }
}
"""


def run_graphql(query: str, variables: dict[str, Any]) -> dict[str, Any]:
    """Execute a vetted GraphQL query and explicitly check for HTTP 200 errors."""
    try:
        response = httpx.post(
            CATALOG_GRAPHQL_URL,
            json={"query": query, "variables": variables},
            timeout=5.0,
        )
        response.raise_for_status()
        payload = response.json()
    except httpx.HTTPStatusError as exc:
        return {
            "ok": False,
            "code": f"HTTP_{exc.response.status_code}",
            "message": f"GraphQL server returned HTTP {exc.response.status_code}.",
            "retryable": exc.response.status_code >= 500,
        }
    except httpx.RequestError as exc:
        return {
            "ok": False,
            "code": "CONNECTION_ERROR",
            "message": f"Could not reach GraphQL API: {exc}",
            "retryable": True,
        }

    # CRITICAL: GraphQL returns HTTP 200 OK even when `errors` is present!
    if payload.get("errors"):
        first_error = payload["errors"][0].get("message", "Unknown GraphQL error")
        return {
            "ok": False,
            "code": "GRAPHQL_ERROR",
            "message": first_error,
            "retryable": False,
        }

    return {"ok": True, "data": payload.get("data", {})}


def get_product_stock(sku: str) -> dict[str, Any]:
    """Fetch product price and inventory by SKU."""
    result = run_graphql(PRODUCT_QUERY, {"sku": sku.strip().upper()})
    if not result["ok"]:
        return result
    return {"ok": True, "product": result["data"]["product"]}


def get_customer_profile(customer_id: str) -> dict[str, Any]:
    """Fetch customer name and loyalty tier by customer ID."""
    result = run_graphql(CUSTOMER_QUERY, {"customerId": customer_id.strip().upper()})
    if not result["ok"]:
        return result
    return {"ok": True, "customer": result["data"]["customer"]}


if __name__ == "__main__":
    print("=== 1. Valid Product Query (SKU-LAPTOP-1) ===")
    print(json.dumps(get_product_stock("SKU-LAPTOP-1"), indent=2))

    print("\n=== 2. Valid Customer Query (CUST-101) ===")
    print(json.dumps(get_customer_profile("CUST-101"), indent=2))

    print("\n=== 3. Restricted SKU Trap (HTTP 200 OK with errors[]) ===")
    print(json.dumps(get_product_stock("SKU-RESTRICTED"), indent=2))

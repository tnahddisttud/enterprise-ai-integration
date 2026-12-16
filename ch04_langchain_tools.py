"""Chapter 4: Wrapping Enterprise APIs into Typed LangChain @tool Functions.

Enterprise Reality:
- Never expose raw HTTP/GraphQL/SOAP calls directly to an LLM.
- Give every tool:
  1. A clear verb_noun name and docstring
  2. A strict Pydantic args_schema so the LLM passes exact arguments
  3. Built-in redaction, error normalization, and idempotency keys
"""

import json
from typing import Any

from langchain.tools import tool
from pydantic import BaseModel, Field

from ch01_rest_orders import get_clean_order
from ch02_graphql_catalog import get_customer_profile, get_product_stock
from ch03_soap_refunds import issue_refund, quote_refund


class OrderIdInput(BaseModel):
    order_id: str = Field(description="Order ID, e.g. 'ORD-1001'")


class SkuInput(BaseModel):
    sku: str = Field(description="Product SKU code, e.g. 'SKU-LAPTOP-1'")


class CustomerIdInput(BaseModel):
    customer_id: str = Field(description="Customer ID, e.g. 'CUST-101'")


class IssueRefundInput(BaseModel):
    order_id: str = Field(description="Order ID to refund, e.g. 'ORD-1001'")
    reason: str = Field(description="Short reason for the refund request")


@tool(args_schema=OrderIdInput)
def lookup_order(order_id: str) -> dict[str, Any]:
    """Look up an order's status, SKU, customer ID, and price from the REST Orders API."""
    return get_clean_order(order_id)


@tool(args_schema=SkuInput)
def check_product_stock(sku: str) -> dict[str, Any]:
    """Check a product's price, stock availability, and warehouse from GraphQL."""
    return get_product_stock(sku)


@tool(args_schema=CustomerIdInput)
def get_customer_tier(customer_id: str) -> dict[str, Any]:
    """Get a customer's name, loyalty tier, and points balance from GraphQL."""
    return get_customer_profile(customer_id)


@tool(args_schema=OrderIdInput)
def check_refund_quote(order_id: str) -> dict[str, Any]:
    """Check if an order is eligible for a refund and get the exact USD amount via SOAP."""
    return quote_refund(order_id)


@tool(args_schema=IssueRefundInput)
def process_refund(order_id: str, reason: str) -> dict[str, Any]:
    """Issue a refund for a refundable order via SOAP using an automatic idempotency key."""
    safe_client_ref = f"agent-refund-{order_id.strip().upper()}"
    return issue_refund(order_id=order_id, client_ref=safe_client_ref, reason=reason)


ALL_ECOMMERCE_TOOLS = [
    lookup_order,
    check_product_stock,
    get_customer_tier,
    check_refund_quote,
    process_refund,
]


if __name__ == "__main__":
    print("=== 1. Tool Schema Sent to the LLM (lookup_order) ===")
    print(json.dumps(lookup_order.args_schema.model_json_schema(), indent=2))

    print("\n=== 2. Calling Tools Directly (No LLM Needed Yet!) ===")
    print("REST   ->", json.dumps(lookup_order.invoke({"order_id": "ORD-1001"}), indent=2))
    print("GraphQL->", json.dumps(check_product_stock.invoke({"sku": "SKU-HEADSET-3"}), indent=2))
    print("SOAP   ->", json.dumps(check_refund_quote.invoke({"order_id": "ORD-1001"}), indent=2))

"""Chapter 3: Integrating with a Legacy SOAP API using Zeep.

Enterprise Reality:
- Legacy billing/ERP systems often expose SOAP XML + WSDL contracts and
  require WS-Security (UsernameToken) inside the SOAP Header.
- Trap 1: HTTP 200 OK only means XML was delivered! Business failures arrive
  inside the body as ResultCd="E".
- Trap 2: Money is returned in integer cents (12999 = $129.99). Divide by 100!
- Trap 3: Writes must pass a ClientRef idempotency key to prevent double refunds.
"""

import json
import os
from typing import Any

from dotenv import load_dotenv
from zeep import Client
from zeep.exceptions import Fault
from zeep.transports import Transport
from zeep.wsse.username import UsernameToken

load_dotenv()

BILLING_SOAP_WSDL_URL = os.getenv(
    "BILLING_SOAP_WSDL_URL",
    "http://localhost:8003/ws/RefundService?wsdl",
)
SOAP_USERNAME = os.getenv("SOAP_USERNAME", "INTG01")
SOAP_PASSWORD = os.getenv("SOAP_PASSWORD", "demo-secret")


def _get_soap_client() -> Client:
    """Create a Zeep SOAP client authenticated with WS-Security."""
    return Client(
        wsdl=BILLING_SOAP_WSDL_URL,
        wsse=UsernameToken(SOAP_USERNAME, SOAP_PASSWORD),
        transport=Transport(timeout=5),
    )


def quote_refund(order_id: str) -> dict[str, Any]:
    """Ask the legacy SOAP service how much refund an order qualifies for."""
    try:
        client = _get_soap_client()
        reply = client.service.QuoteRefund(OrderId=order_id.strip().upper())
    except Fault as exc:
        return {"ok": False, "code": "SOAP_FAULT", "message": str(exc), "retryable": False}
    except Exception as exc:
        return {"ok": False, "code": "CONNECTION_ERROR", "message": str(exc), "retryable": True}

    # Trap 1: Check ResultCd even though HTTP status was 200 OK!
    if reply.ResultCd != "S":
        return {
            "ok": False,
            "code": reply.ErrCd or "SOAP_BUSINESS_ERROR",
            "message": reply.ErrTxt or "Refund quote rejected.",
            "retryable": False,
        }

    # Trap 2: Convert integer cents -> USD dollars (prevents 100x money hallucination!)
    refund_usd = round(reply.RefundAmtCents / 100, 2)
    return {
        "ok": True,
        "order_id": reply.OrderId,
        "refund_usd": refund_usd,
        "currency": reply.Currency,
    }


def issue_refund(order_id: str, client_ref: str, reason: str) -> dict[str, Any]:
    """Issue a refund using a ClientRef idempotency key so retries stay safe."""
    try:
        client = _get_soap_client()
        reply = client.service.IssueRefund(
            OrderId=order_id.strip().upper(),
            ClientRef=client_ref,
            Reason=reason,
        )
    except Fault as exc:
        return {"ok": False, "code": "SOAP_FAULT", "message": str(exc), "retryable": False}
    except Exception as exc:
        return {"ok": False, "code": "CONNECTION_ERROR", "message": str(exc), "retryable": True}

    if reply.ResultCd != "S":
        return {
            "ok": False,
            "code": reply.ErrCd or "SOAP_BUSINESS_ERROR",
            "message": reply.ErrTxt or "Refund request rejected.",
            "retryable": False,
        }

    return {
        "ok": True,
        "refund_id": reply.RefundId,
        "order_id": reply.OrderId,
        "refund_usd": round(reply.RefundAmtCents / 100, 2),
        "currency": reply.Currency,
        "already_processed": bool(reply.AlreadyProcessed),
    }


if __name__ == "__main__":
    print("=== 1. Quote Refund for ORD-1001 (Cents -> USD conversion) ===")
    print(json.dumps(quote_refund("ORD-1001"), indent=2))

    print("\n=== 2. Non-Refundable Order Trap (ResultCd='E' inside HTTP 200) ===")
    print(json.dumps(quote_refund("ORD-1003"), indent=2))

    print("\n=== 3. Idempotent Refund Write (Same ClientRef twice = 1 refund!) ===")
    first_try = issue_refund("ORD-1001", client_ref="demo-req-1001", reason="Damaged box")
    second_try = issue_refund("ORD-1001", client_ref="demo-req-1001", reason="Damaged box")
    print("Attempt 1:", json.dumps(first_try, indent=2))
    print("Attempt 2:", json.dumps(second_try, indent=2))

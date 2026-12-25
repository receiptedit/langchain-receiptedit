"""A stand-in for the ReceiptEdit API: the real client with a fake transport."""

from __future__ import annotations

import json
from typing import Any

from receiptedit import ReceiptEdit
from receiptedit._client import _Response

ZIP_98101 = {
    "zip": "98101",
    "state": "Washington",
    "state_code": "WA",
    "rate_pct": 10.55,
    "rates": [{"combined_rate_pct": 10.55, "jurisdiction": "SEATTLE", "share": 1}],
    "mixed": False,
    "accuracy": "zip_plus_4",
    "attribution": "Data by ReceiptEdit (https://receiptedit.com). Attribution required.",
}
STATE_TX = {"state": "Texas", "state_sales_tax_pct": 6.25, "avg_combined_sales_tax_pct": 8.2}
COUNTRY_DE = {"code": "DE", "name": "Germany", "tax_name": "VAT", "standard_rate": 19}
REGION_CA_QC = {"country": "CA", "code": "QC", "name": "Quebec", "combined_rate": 14.975}


def link_body(kind: str) -> dict[str, Any]:
    return {
        "document_id": "0b9f6f9e-0000-4000-8000-000000000001",
        "document_type": kind,
        "download_url": f"https://receiptedit.com/api/v1/files/test-{kind}.pdf",
        "expires_at": "2026-12-26T12:00:00Z",
        "file_name": f"{kind}.pdf",
        "format": "pdf",
        "totals": {"currency": "USD", "subtotal": 13, "tax": 1.07, "total": 14.07},
        "remaining": 299,
    }


class FakeTransport:
    """Records each request and answers like the API does."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def __call__(
        self,
        method: str,
        url: str,
        headers: dict[str, str],
        data: bytes | None,
        timeout: float,
    ) -> _Response:
        body = json.loads(data.decode("utf-8")) if data else None
        self.calls.append({"method": method, "url": url, "headers": dict(headers), "body": body})
        path = url.split("://", 1)[1].split("/", 1)[1]
        path = "/" + path
        if path == "/api/v1/sales-tax/zip/98101":
            return self._json(200, ZIP_98101)
        if path == "/api/v1/sales-tax/zip/00000":
            return self._json(
                404, {"error": "zip_not_found", "message": "Not a US ZIP code we know."}
            )
        if path == "/api/v1/sales-tax/tx":
            return self._json(200, STATE_TX)
        if path == "/api/v1/tax-rates/DE":
            return self._json(200, COUNTRY_DE)
        if path == "/api/v1/tax-rates/CA/QC":
            return self._json(200, REGION_CA_QC)
        if path == "/api/v1/tax-rates/ZZ":
            return self._json(
                404, {"error": {"code": "NOT_FOUND", "message": "Send a two-letter country code."}}
            )
        if path in ("/api/v1/receipts", "/api/v1/invoices"):
            auth = headers.get("Authorization", "")
            if auth != "Bearer re_test_key":
                return self._json(
                    401, {"error": {"code": "INVALID_KEY", "message": "This API key is not valid."}}
                )
            if not body or not body.get("items"):
                return self._json(
                    400,
                    {
                        "error": {
                            "code": "INVALID_INPUT",
                            "message": "items is required.",
                            "field": "items",
                        }
                    },
                )
            kind = "receipt" if path.endswith("receipts") else "invoice"
            return self._json(
                200,
                link_body(kind),
                {"X-ReceiptEdit-Total": "14.07 USD", "X-RateLimit-Remaining-Month": "299"},
            )
        return self._json(404, {"error": {"code": "NOT_FOUND", "message": f"No route {path}"}})

    @staticmethod
    def _json(status: int, payload: Any, extra: dict[str, str] | None = None) -> _Response:
        headers = {"Content-Type": "application/json", **(extra or {})}
        return _Response(status, headers, json.dumps(payload).encode("utf-8"))


def fake_client(api_key: str = "re_test_key") -> tuple[ReceiptEdit, FakeTransport]:
    transport = FakeTransport()
    client = ReceiptEdit(api_key=api_key, transport=transport, sleep=lambda _s: None)
    return client, transport

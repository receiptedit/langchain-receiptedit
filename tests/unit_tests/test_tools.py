"""Behavior tests for the ReceiptEdit tools against a stand-in API (no network)."""

from __future__ import annotations

import json

from langchain_core.messages import ToolMessage

from langchain_receiptedit import (
    ReceiptEditCreateInvoiceTool,
    ReceiptEditCreateReceiptTool,
    ReceiptEditSalesTaxTool,
    ReceiptEditToolkit,
    ReceiptEditVATRateTool,
)
from tests.fakes import fake_client
from tests.unit_tests.test_standard import INVOICE_ARGS, RECEIPT_ARGS


def test_sales_tax_by_zip_sends_no_key() -> None:
    client, transport = fake_client()
    result = ReceiptEditSalesTaxTool(client=client).invoke({"zip_code": " 98101 "})
    assert result["rate_pct"] == 10.55
    assert "Attribution" in result["attribution"]
    call = transport.calls[0]
    assert call["url"] == "https://receiptedit.com/api/v1/sales-tax/zip/98101"
    assert "Authorization" not in call["headers"]


def test_sales_tax_by_state_code() -> None:
    client, transport = fake_client()
    result = ReceiptEditSalesTaxTool(client=client).invoke({"state": "TX"})
    assert result["state_sales_tax_pct"] == 6.25
    assert transport.calls[0]["url"].endswith("/api/v1/sales-tax/tx")


def test_sales_tax_zip_wins_over_state() -> None:
    client, transport = fake_client()
    ReceiptEditSalesTaxTool(client=client).invoke({"zip_code": "98101", "state": "TX"})
    assert transport.calls[0]["url"].endswith("/zip/98101")


def test_sales_tax_needs_zip_or_state() -> None:
    client, transport = fake_client()
    result = ReceiptEditSalesTaxTool(client=client).invoke({})
    assert isinstance(result, str)
    assert "zip_code" in result
    assert transport.calls == []


def test_sales_tax_unknown_zip_is_reported() -> None:
    client, _ = fake_client()
    result = ReceiptEditSalesTaxTool(client=client).invoke({"zip_code": "00000"})
    assert "ZIP_NOT_FOUND" in result


def test_sales_tax_bad_zip_format_makes_no_request() -> None:
    client, transport = fake_client()
    result = ReceiptEditSalesTaxTool(client=client).invoke({"zip_code": "9810"})
    assert "INVALID_INPUT" in result
    assert transport.calls == []


def test_vat_rate_country_and_region() -> None:
    client, transport = fake_client()
    tool = ReceiptEditVATRateTool(client=client)
    assert tool.invoke({"country": "de"})["standard_rate"] == 19
    assert tool.invoke({"country": "CA", "region": "QC"})["combined_rate"] == 14.975
    assert transport.calls[0]["url"].endswith("/api/v1/tax-rates/DE")
    assert transport.calls[1]["url"].endswith("/api/v1/tax-rates/CA/QC")
    assert all("Authorization" not in c["headers"] for c in transport.calls)


def test_vat_rate_errors() -> None:
    client, transport = fake_client()
    tool = ReceiptEditVATRateTool(client=client)
    assert "NOT_FOUND" in tool.invoke({"country": "ZZ"})
    assert "INVALID_INPUT" in tool.invoke({"country": "Germany"})
    assert len(transport.calls) == 1


def test_create_receipt_sends_link_request() -> None:
    client, transport = fake_client()
    result = ReceiptEditCreateReceiptTool(client=client).invoke(
        {**RECEIPT_ARGS, "currency": "USD", "extra_fields": {"barcode": "R-1", "output": "file"}},
    )
    assert result["download_url"].startswith("https://receiptedit.com/")
    assert result["link_valid_for"] == "24 hours"
    assert result["total"] == "14.07 USD"
    assert result["documents_left_this_month"] == 299
    call = transport.calls[0]
    assert call["url"].endswith("/api/v1/receipts")
    assert call["headers"]["Authorization"] == "Bearer re_test_key"
    assert call["headers"]["Idempotency-Key"]
    body = call["body"]
    assert body["output"] == "link"
    assert body["barcode"] == "R-1"
    assert body["items"][1] == {"description": "Latte", "quantity": 1, "unit_price": 4.75}
    assert body["seller"]["name"] == "Elm Street Bakehouse"
    assert "buyer" not in body
    assert "extra_fields" not in body


def test_create_invoice_uses_invoice_endpoint() -> None:
    client, transport = fake_client()
    result = ReceiptEditCreateInvoiceTool(client=client).invoke(INVOICE_ARGS)
    assert "invoice" in result["download_url"]
    body = transport.calls[0]["body"]
    assert transport.calls[0]["url"].endswith("/api/v1/invoices")
    assert body["buyer"]["name"] == "Contoso Ltd"
    assert body["due_date"] == "2027-01-18"


def test_create_without_key_explains_how_to_get_one() -> None:
    client, transport = fake_client(api_key="")
    result = ReceiptEditCreateReceiptTool(client=client).invoke(RECEIPT_ARGS)
    assert "https://receiptedit.com/account/developer" in result
    assert transport.calls == []


def test_create_without_key_from_settings(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.delenv("RECEIPTEDIT_API_KEY", raising=False)
    result = ReceiptEditCreateInvoiceTool().invoke(INVOICE_ARGS)
    assert "RECEIPTEDIT_API_KEY" in result


def test_create_with_bad_key() -> None:
    client, _ = fake_client(api_key="re_wrong")
    result = ReceiptEditCreateInvoiceTool(client=client).invoke(INVOICE_ARGS)
    assert "INVALID_KEY" in result
    assert "account/developer" in result


def test_create_tool_call_returns_json_message() -> None:
    client, _ = fake_client()
    tool = ReceiptEditCreateReceiptTool(client=client)
    message = tool.invoke(
        {"args": RECEIPT_ARGS, "id": "call-1", "name": tool.name, "type": "tool_call"}
    )
    assert isinstance(message, ToolMessage)
    assert json.loads(message.content)["download_url"]


def test_key_is_secret(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("RECEIPTEDIT_API_KEY", "re_live_secret_value")
    tool = ReceiptEditCreateReceiptTool()
    assert tool.api_key is not None
    assert tool.api_key.get_secret_value() == "re_live_secret_value"
    assert "re_live_secret_value" not in repr(tool)
    assert "re_live_secret_value" not in str(tool.model_dump())


def test_base_url_from_env(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("RECEIPTEDIT_BASE_URL", "http://localhost:3074")
    assert ReceiptEditSalesTaxTool().base_url == "http://localhost:3074"


def test_schemas_for_models() -> None:
    receipt = ReceiptEditCreateReceiptTool().tool_call_schema.model_json_schema()
    assert set(receipt["required"]) == {"seller", "items"}
    invoice = ReceiptEditCreateInvoiceTool().tool_call_schema.model_json_schema()
    assert "due_date" in invoice["properties"]
    vat = ReceiptEditVATRateTool().tool_call_schema.model_json_schema()
    assert vat["required"] == ["country"]


def test_toolkit() -> None:
    client, transport = fake_client()
    tools = ReceiptEditToolkit(client=client).get_tools()
    names = [t.name for t in tools]
    assert names == [
        "receiptedit_sales_tax",
        "receiptedit_vat_rate",
        "receiptedit_create_receipt",
        "receiptedit_create_invoice",
    ]
    tools[0].invoke({"zip_code": "98101"})
    assert len(transport.calls) == 1
    free = ReceiptEditToolkit(include_document_tools=False).get_tools()
    assert [t.name for t in free] == ["receiptedit_sales_tax", "receiptedit_vat_rate"]


async def test_async_invoke() -> None:
    client, _ = fake_client()
    result = await ReceiptEditVATRateTool(client=client).ainvoke({"country": "DE"})
    assert result["tax_name"] == "VAT"

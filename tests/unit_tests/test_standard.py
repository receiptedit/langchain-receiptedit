"""LangChain standard unit tests for every ReceiptEdit tool."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import BaseTool
from langchain_tests.unit_tests import ToolsUnitTests

from langchain_receiptedit import (
    ReceiptEditCreateInvoiceTool,
    ReceiptEditCreateReceiptTool,
    ReceiptEditSalesTaxTool,
    ReceiptEditVATRateTool,
)

ENV_KEY = ({"RECEIPTEDIT_API_KEY": "re_env_key"}, {}, {"api_key": "re_env_key"})


class TestSalesTaxToolUnit(ToolsUnitTests):
    @property
    def tool_constructor(self) -> type[BaseTool]:
        return ReceiptEditSalesTaxTool

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return {"zip_code": "98101"}

    @property
    def init_from_env_params(self) -> tuple[dict[str, str], dict[str, Any], dict[str, Any]]:
        return ENV_KEY


class TestVATRateToolUnit(ToolsUnitTests):
    @property
    def tool_constructor(self) -> type[BaseTool]:
        return ReceiptEditVATRateTool

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return {"country": "CA", "region": "QC"}

    @property
    def init_from_env_params(self) -> tuple[dict[str, str], dict[str, Any], dict[str, Any]]:
        return ENV_KEY


RECEIPT_ARGS = {
    "seller": {"name": "Elm Street Bakehouse", "address": "5 Elm Street\nAustin, TX 78701"},
    "items": [
        {"description": "Sourdough loaf", "quantity": 2, "unit_price": 6.5},
        {"description": "Latte", "unit_price": 4.75},
    ],
    "tax_rate": 8.25,
    "payment_method": "Card",
}

INVOICE_ARGS = {
    "number": "INV-1001",
    "date": "2026-12-19",
    "due_date": "2027-01-18",
    "seller": {"name": "Northwind Studio", "email": "billing@northwind.example"},
    "buyer": {"name": "Contoso Ltd", "address": "400 Pine Avenue\nSeattle, WA 98101"},
    "items": [{"description": "Website design", "quantity": 1, "unit_price": 1200}],
    "tax_rate": 8.25,
    "tax_label": "Sales tax",
}


class TestCreateReceiptToolUnit(ToolsUnitTests):
    @property
    def tool_constructor(self) -> type[BaseTool]:
        return ReceiptEditCreateReceiptTool

    @property
    def tool_constructor_params(self) -> dict[str, Any]:
        return {"api_key": "re_test_key"}

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return RECEIPT_ARGS

    @property
    def init_from_env_params(self) -> tuple[dict[str, str], dict[str, Any], dict[str, Any]]:
        return ENV_KEY


class TestCreateInvoiceToolUnit(ToolsUnitTests):
    @property
    def tool_constructor(self) -> type[BaseTool]:
        return ReceiptEditCreateInvoiceTool

    @property
    def tool_constructor_params(self) -> dict[str, Any]:
        return {"api_key": "re_test_key"}

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return INVOICE_ARGS

    @property
    def init_from_env_params(self) -> tuple[dict[str, str], dict[str, Any], dict[str, Any]]:
        return ENV_KEY

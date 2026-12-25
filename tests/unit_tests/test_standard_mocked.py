"""LangChain standard tool-call tests, run offline against a stand-in API."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import BaseTool
from langchain_tests.integration_tests import ToolsIntegrationTests

from langchain_receiptedit import (
    ReceiptEditCreateInvoiceTool,
    ReceiptEditCreateReceiptTool,
    ReceiptEditSalesTaxTool,
    ReceiptEditVATRateTool,
)
from tests.fakes import fake_client
from tests.unit_tests.test_standard import INVOICE_ARGS, RECEIPT_ARGS


class TestSalesTaxToolMocked(ToolsIntegrationTests):
    @property
    def tool_constructor(self) -> BaseTool:
        return ReceiptEditSalesTaxTool(client=fake_client()[0])

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return {"zip_code": "98101"}


class TestVATRateToolMocked(ToolsIntegrationTests):
    @property
    def tool_constructor(self) -> BaseTool:
        return ReceiptEditVATRateTool(client=fake_client()[0])

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return {"country": "DE"}


class TestCreateReceiptToolMocked(ToolsIntegrationTests):
    @property
    def tool_constructor(self) -> BaseTool:
        return ReceiptEditCreateReceiptTool(client=fake_client()[0])

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return RECEIPT_ARGS


class TestCreateInvoiceToolMocked(ToolsIntegrationTests):
    @property
    def tool_constructor(self) -> BaseTool:
        return ReceiptEditCreateInvoiceTool(client=fake_client()[0])

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return INVOICE_ARGS

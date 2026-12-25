"""Live tests against https://receiptedit.com. Run with RECEIPTEDIT_LIVE=1.

The lookups need no key and are not counted. The document tests also need
RECEIPTEDIT_TEST_KEY and each makes one real document.
"""

from __future__ import annotations

import os
from typing import Any

import pytest
from langchain_core.tools import BaseTool
from langchain_tests.integration_tests import ToolsIntegrationTests

from langchain_receiptedit import (
    ReceiptEditCreateReceiptTool,
    ReceiptEditSalesTaxTool,
    ReceiptEditVATRateTool,
)

pytestmark = pytest.mark.skipif(
    os.environ.get("RECEIPTEDIT_LIVE") != "1",
    reason="set RECEIPTEDIT_LIVE=1 to call the live API",
)


class TestSalesTaxToolLive(ToolsIntegrationTests):
    @property
    def tool_constructor(self) -> type[BaseTool]:
        return ReceiptEditSalesTaxTool

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return {"zip_code": "98101"}


class TestVATRateToolLive(ToolsIntegrationTests):
    @property
    def tool_constructor(self) -> type[BaseTool]:
        return ReceiptEditVATRateTool

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return {"country": "CA", "region": "QC"}


def test_zip_rate() -> None:
    result = ReceiptEditSalesTaxTool().invoke({"zip_code": "98101"})
    assert result["state_code"] == "WA"
    assert result["rate_pct"] > 6.5


def test_state_rate() -> None:
    result = ReceiptEditSalesTaxTool().invoke({"state": "TX"})
    assert result["state_sales_tax_pct"] == 6.25


def test_unknown_zip() -> None:
    result = ReceiptEditSalesTaxTool().invoke({"zip_code": "00000"})
    assert "ZIP_NOT_FOUND" in result


def test_vat_rates() -> None:
    germany = ReceiptEditVATRateTool().invoke({"country": "DE"})
    assert germany["standard_rate"] == 19
    quebec = ReceiptEditVATRateTool().invoke({"country": "CA", "region": "QC"})
    assert quebec["combined_rate"] == pytest.approx(14.975)


def test_create_without_key_is_refused_locally() -> None:
    result = ReceiptEditCreateReceiptTool(api_key="").invoke(
        {"seller": {"name": "Test"}, "items": [{"description": "Test", "unit_price": 1}]},
    )
    assert "account/developer" in result


@pytest.mark.skipif(not os.environ.get("RECEIPTEDIT_TEST_KEY"), reason="needs RECEIPTEDIT_TEST_KEY")
def test_create_receipt_link() -> None:
    tool = ReceiptEditCreateReceiptTool(api_key=os.environ["RECEIPTEDIT_TEST_KEY"])
    result = tool.invoke(
        {
            "seller": {"name": "Elm Street Bakehouse"},
            "items": [{"description": "Sourdough loaf", "quantity": 2, "unit_price": 6.5}],
            "tax_rate": 8.25,
        },
    )
    assert result["download_url"].startswith("https://")

"""ReceiptEdit toolkit: every ReceiptEdit tool with one set of settings."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import BaseTool, BaseToolkit
from langchain_core.utils import from_env, secret_from_env
from pydantic import ConfigDict, Field, SecretStr

from langchain_receiptedit._utilities import DEFAULT_BASE_URL
from langchain_receiptedit.tools import (
    ReceiptEditCreateInvoiceTool,
    ReceiptEditCreateReceiptTool,
    ReceiptEditSalesTaxTool,
    ReceiptEditVATRateTool,
)


class ReceiptEditToolkit(BaseToolkit):
    r"""ReceiptEdit toolkit: receipt maker, invoice generator, sales tax and VAT rates.

    Setup:
        ```bash
        pip install -U langchain-receiptedit
        export RECEIPTEDIT_API_KEY="re_live_..."  # only for receipts and invoices
        ```

    Instantiation:
        ```python
        from langchain_receiptedit import ReceiptEditToolkit

        toolkit = ReceiptEditToolkit()
        tools = toolkit.get_tools()
        ```

    Without a key, `include_document_tools=False` gives only the two free lookups.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    api_key: SecretStr | None = Field(
        default_factory=secret_from_env("RECEIPTEDIT_API_KEY", default=None),
        repr=False,
        exclude=True,
    )
    """Free key from https://receiptedit.com/account/developer (RECEIPTEDIT_API_KEY)."""

    base_url: str = Field(
        default_factory=from_env("RECEIPTEDIT_BASE_URL", default=DEFAULT_BASE_URL),
    )
    """API host. Defaults to https://receiptedit.com."""

    timeout: float = 60.0
    """Seconds to wait for each attempt."""

    client: Any = Field(default=None, exclude=True, repr=False)
    """Optional `receiptedit.ReceiptEdit` instance shared by every tool."""

    include_document_tools: bool = True
    """Include the receipt and invoice tools (they need an API key)."""

    def get_tools(self) -> list[BaseTool]:
        """Return the ReceiptEdit tools."""
        settings: dict[str, Any] = {
            "api_key": self.api_key,
            "base_url": self.base_url,
            "timeout": self.timeout,
            "client": self.client,
        }
        tools: list[BaseTool] = [
            ReceiptEditSalesTaxTool(**settings),
            ReceiptEditVATRateTool(**settings),
        ]
        if self.include_document_tools:
            tools += [
                ReceiptEditCreateReceiptTool(**settings),
                ReceiptEditCreateInvoiceTool(**settings),
            ]
        return tools


__all__ = ["ReceiptEditToolkit"]

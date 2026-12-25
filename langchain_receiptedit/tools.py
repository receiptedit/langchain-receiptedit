"""LangChain tools for the ReceiptEdit API.

ReceiptEdit is a free receipt maker and invoice generator
(https://receiptedit.com/receipt-maker). Sales tax and VAT lookups need no key.
Making receipts and invoices needs a free API key from
https://receiptedit.com/account/developer (RECEIPTEDIT_API_KEY).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Literal, cast

from langchain_core.callbacks import CallbackManagerForToolRun
from langchain_core.tools import BaseTool, ToolException
from langchain_core.utils import from_env, secret_from_env
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from receiptedit import InvoiceRequest, ReceiptEdit, ReceiptEditError, ReceiptRequest

from langchain_receiptedit._utilities import (
    DEFAULT_BASE_URL,
    KEY_URL,
    build_client,
    clean,
    link_summary,
    tax_rates,
    tool_error,
)

Language = Literal["en", "es", "fr", "de", "pt", "it", "nl", "hi", "ar", "zh", "ja"]


class _ReceiptEditBaseTool(BaseTool):
    """Shared settings: API key, base URL and an optional ready-made client."""

    api_key: SecretStr | None = Field(
        default_factory=secret_from_env("RECEIPTEDIT_API_KEY", default=None),
        repr=False,
        exclude=True,
    )
    """Free key from https://receiptedit.com/account/developer.

    Read from RECEIPTEDIT_API_KEY when not passed. Only the receipt and
    invoice tools need it."""

    base_url: str = Field(
        default_factory=from_env("RECEIPTEDIT_BASE_URL", default=DEFAULT_BASE_URL),
    )
    """API host. Defaults to https://receiptedit.com."""

    timeout: float = 60.0
    """Seconds to wait for each attempt."""

    client: Any = Field(default=None, exclude=True, repr=False)
    """Optional `receiptedit.ReceiptEdit` instance to use instead of a new one."""

    handle_tool_error: bool | str | Callable[[ToolException], str] | None = True
    """Return API errors to the model as text instead of raising."""

    def _client(self) -> ReceiptEdit:
        if self.client is not None:
            return cast("ReceiptEdit", self.client)
        return build_client(self.api_key, self.base_url, self.timeout)

    def _has_key(self) -> bool:
        if self.client is not None:
            return bool(getattr(self.client, "api_key", None))
        return bool(self.api_key and self.api_key.get_secret_value())


# Sales tax (no key) ----------------------------------------------------------


class ReceiptEditSalesTaxInput(BaseModel):
    """Input for ReceiptEditSalesTaxTool. Give a ZIP code or a state."""

    zip_code: str | None = Field(
        default=None,
        description='US ZIP code, 5 digits or ZIP+4, for example "98101".',
    )
    state: str | None = Field(
        default=None,
        description=(
            'US state as a name, slug or two-letter code, for example "Texas", '
            '"new-york" or "CA". Used when no ZIP code is given.'
        ),
    )


class ReceiptEditSalesTaxTool(_ReceiptEditBaseTool):
    r"""US sales tax rate by ZIP code or state from ReceiptEdit. No API key needed.

    Setup:
        ```bash
        pip install -U langchain-receiptedit
        ```

    Instantiation:
        ```python
        from langchain_receiptedit import ReceiptEditSalesTaxTool

        tool = ReceiptEditSalesTaxTool()
        ```

    Invocation with args:
        ```python
        tool.invoke({"zip_code": "98101"})
        ```

        ```python
        {"zip": "98101", "state": "Washington", "rate_pct": 10.55, "mixed": False, ...}
        ```

    Invocation with ToolCall:
        ```python
        tool.invoke(
            {
                "args": {"state": "TX"},
                "id": "1",
                "name": tool.name,
                "type": "tool_call",
            }
        )
        ```
    """

    name: str = "receiptedit_sales_tax"
    description: str = (
        "Look up the current US sales tax rate. Give zip_code for the combined "
        "state and local rate at a ZIP code (with county, city and district parts "
        "and how exact the answer is), or state for the statewide base rate and the "
        "average combined rate. Use it before making a US receipt or invoice, or "
        "when someone asks what sales tax applies in a place."
    )
    args_schema: type[BaseModel] = ReceiptEditSalesTaxInput

    def _run(
        self,
        zip_code: str | None = None,
        state: str | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> dict[str, Any]:
        """Look up the rate."""
        client = self._client()
        try:
            if zip_code and zip_code.strip():
                return dict(client.sales_tax.zip(zip_code.strip()))
            if state and state.strip():
                return dict(client.sales_tax.get(state.strip()))
        except ReceiptEditError as error:
            raise tool_error(error) from error
        msg = 'Give zip_code (for example "98101") or state (for example "Texas").'
        raise ToolException(msg)


# VAT, GST and sales tax rates by country (no key) ---------------------------


class ReceiptEditVATRateInput(BaseModel):
    """Input for ReceiptEditVATRateTool."""

    country: str = Field(
        description='Two-letter country code (ISO 3166-1), for example "DE", "GB", "IN" or "CA".',
    )
    region: str | None = Field(
        default=None,
        description=(
            "Optional province or state code or name where rates differ inside the "
            'country, for example "QC" for Quebec or "ON" for Ontario.'
        ),
    )


class ReceiptEditVATRateTool(_ReceiptEditBaseTool):
    r"""VAT, GST or sales tax rates for a country (and region) from ReceiptEdit. No key needed.

    Setup:
        ```bash
        pip install -U langchain-receiptedit
        ```

    Instantiation:
        ```python
        from langchain_receiptedit import ReceiptEditVATRateTool

        tool = ReceiptEditVATRateTool()
        ```

    Invocation with args:
        ```python
        tool.invoke({"country": "DE"})
        ```

        ```python
        {"code": "DE", "name": "Germany", "tax_name": "VAT", "standard_rate": 19,
         "reduced_rates": [{"rate": 7, "applies_to": "most food, ..."}], ...}
        ```

    Invocation with ToolCall:
        ```python
        tool.invoke(
            {
                "args": {"country": "CA", "region": "QC"},
                "id": "1",
                "name": tool.name,
                "type": "tool_call",
            }
        )
        ```
    """

    name: str = "receiptedit_vat_rate"
    description: str = (
        "Look up the VAT, GST or sales tax rates of a country: standard, reduced "
        "and zero rates with what they apply to, the tax number label and format, "
        "and coming changes. Give a two-letter country code, plus region for a "
        "province or state where the rate differs (for example CA and QC). Use it "
        "to pick the right tax rate for a receipt or invoice outside the US."
    )
    args_schema: type[BaseModel] = ReceiptEditVATRateInput

    def _run(
        self,
        country: str,
        region: str | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> dict[str, Any]:
        """Look up the rates."""
        try:
            return dict(tax_rates(self._client(), country, region))
        except ReceiptEditError as error:
            raise tool_error(error) from error


# Documents (key needed) ------------------------------------------------------


class ReceiptEditParty(BaseModel):
    """A seller or buyer printed on the document."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(description="Business or person name.")
    address: str | None = Field(
        default=None,
        description="Postal address, up to 6 lines separated by \\n.",
    )
    email: str | None = Field(default=None, description="Email address.")
    phone: str | None = Field(default=None, description="Phone number.")
    website: str | None = Field(default=None, description="Website.")
    tax_id: str | None = Field(
        default=None,
        description="VAT, GST, EIN or other tax number to print.",
    )


class ReceiptEditItem(BaseModel):
    """One line on the document."""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(description="What was sold.")
    quantity: float = Field(default=1, description="Quantity. Default 1.")
    unit_price: float = Field(
        description="Price of one unit, before tax unless prices_include_tax is true."
    )
    unit: str | None = Field(
        default=None, description='Optional unit, for example "hours" or "kg".'
    )
    tax_rate: float | None = Field(
        default=None,
        description="This line's own tax rate in percent, when lines have different rates.",
    )


class _DocumentInput(BaseModel):
    seller: ReceiptEditParty = Field(description="Your business, printed at the top.")
    items: list[ReceiptEditItem] = Field(description="Lines on the document. At least one.")
    number: str | None = Field(default=None, description="Document number, for example R-1001.")
    date: str | None = Field(default=None, description="Date as YYYY-MM-DD. Defaults to today.")
    currency: str | None = Field(
        default=None,
        description="ISO 4217 currency code, for example USD, EUR, GBP or INR. Default USD.",
    )
    tax_rate: float | None = Field(
        default=None,
        description="One tax for the whole document, in percent (for example 8.25).",
    )
    tax_label: str | None = Field(
        default=None,
        description='Name of the tax line, for example "Sales tax", "VAT" or "GST".',
    )
    prices_include_tax: bool | None = Field(
        default=None,
        description="true when the unit prices already include tax (common for VAT and GST).",
    )
    discount: float | None = Field(
        default=None, description="Amount taken off the subtotal before tax."
    )
    notes: str | None = Field(default=None, description="Note printed at the bottom.")
    language: Language | None = Field(
        default=None,
        description="Language of the printed labels. Default en.",
    )
    format: Literal["pdf", "png"] | None = Field(
        default=None, description="File type. Default pdf."
    )
    extra_fields: dict[str, Any] | None = Field(
        default=None,
        description=(
            "Any other field from the ReceiptEdit API "
            "(https://receiptedit.com/api/v1/openapi.json), "
            'for example {"qr_code": "https://example.com/pay", "custom_fields": [...]}.'
        ),
    )


class ReceiptEditCreateReceiptInput(_DocumentInput):
    """Input for ReceiptEditCreateReceiptTool."""

    document_type: Literal["receipt", "donation_receipt", "rent_receipt"] | None = Field(
        default=None,
        description="Kind of receipt. Default receipt.",
    )
    layout: Literal["thermal", "simple"] | None = Field(
        default=None,
        description="thermal looks like a till slip; simple is a full page. Default thermal.",
    )
    buyer: ReceiptEditParty | None = Field(default=None, description="Optional customer.")
    time: str | None = Field(
        default=None, description="Time printed on the receipt, for example 14:35."
    )
    payment_method: str | None = Field(
        default=None,
        description='How the customer paid, for example "Card", "Cash" or "Visa 4242".',
    )
    tip: float | None = Field(default=None, description="Tip amount.")
    amount_paid: float | None = Field(
        default=None,
        description="Amount handed over. More than the total prints change. Defaults to the total.",
    )


class ReceiptEditCreateInvoiceInput(_DocumentInput):
    """Input for ReceiptEditCreateInvoiceTool."""

    document_type: (
        Literal[
            "invoice",
            "quote",
            "estimate",
            "proforma",
            "credit_note",
            "purchase_order",
            "packing_slip",
        ]
        | None
    ) = Field(default=None, description="Kind of document. Default invoice.")
    layout: Literal["classic", "modern"] | None = Field(
        default=None, description="Default classic."
    )
    buyer: ReceiptEditParty | None = Field(default=None, description="The customer being billed.")
    due_date: str | None = Field(default=None, description="Due date as YYYY-MM-DD.")
    valid_until: str | None = Field(
        default=None,
        description="For quotes, estimates and proforma invoices, as YYYY-MM-DD.",
    )
    shipping: float | None = Field(default=None, description="Shipping added after tax.")
    terms: str | None = Field(default=None, description="Terms printed on the invoice.")
    payment_details: str | None = Field(
        default=None,
        description="How to pay, for example bank details.",
    )


class _CreateDocumentTool(_ReceiptEditBaseTool):
    _kind: str = "receipt"

    def _create(self, arguments: dict[str, Any]) -> dict[str, Any]:
        if not self._has_key():
            msg = (
                f"Making a {self._kind} needs a free ReceiptEdit API key. "
                f"Get one at {KEY_URL} and set RECEIPTEDIT_API_KEY."
            )
            raise ToolException(msg)
        extra = arguments.pop("extra_fields", None) or {}
        body: dict[str, Any] = {**extra, **clean(arguments)}
        body.pop("output", None)
        client = self._client()
        try:
            if self._kind == "receipt":
                link = client.receipts.create_link(cast("ReceiptRequest", body))
            else:
                link = client.invoices.create_link(cast("InvoiceRequest", body))
        except ReceiptEditError as error:
            raise tool_error(error) from error
        return link_summary(link)


class ReceiptEditCreateReceiptTool(_CreateDocumentTool):
    r"""Make a receipt PDF or PNG with ReceiptEdit and get a download link (24 hours).

    Needs a free API key in RECEIPTEDIT_API_KEY
    (https://receiptedit.com/account/developer).

    Setup:
        ```bash
        pip install -U langchain-receiptedit
        export RECEIPTEDIT_API_KEY="re_live_..."
        ```

    Instantiation:
        ```python
        from langchain_receiptedit import ReceiptEditCreateReceiptTool

        tool = ReceiptEditCreateReceiptTool()
        ```

    Invocation with args:
        ```python
        tool.invoke(
            {
                "seller": {"name": "Elm Street Bakehouse"},
                "items": [{"description": "Sourdough loaf", "quantity": 2, "unit_price": 6.5}],
                "tax_rate": 8.25,
                "payment_method": "Card",
            }
        )
        ```

        ```python
        {"download_url": "https://receiptedit.com/api/v1/files/...", "expires_at": "...",
         "link_valid_for": "24 hours", "total": "14.07 USD", ...}
        ```
    """

    name: str = "receiptedit_create_receipt"
    description: str = (
        "Make a receipt as a PDF or PNG file and return a download link that works "
        "for 24 hours. Give the seller, the items with prices, and optionally tax "
        "rate, currency, payment method, tip, date and time. Totals and tax are "
        "worked out for you. Use it when someone asks for a receipt for a sale they made."
    )
    args_schema: type[BaseModel] = ReceiptEditCreateReceiptInput
    _kind: str = "receipt"

    def _run(
        self,
        run_manager: CallbackManagerForToolRun | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Make the receipt."""
        return self._create(_dump(kwargs))


class ReceiptEditCreateInvoiceTool(_CreateDocumentTool):
    r"""Make an invoice, quote or estimate with ReceiptEdit and get a download link (24 hours).

    Needs a free API key in RECEIPTEDIT_API_KEY
    (https://receiptedit.com/account/developer).

    Setup:
        ```bash
        pip install -U langchain-receiptedit
        export RECEIPTEDIT_API_KEY="re_live_..."
        ```

    Instantiation:
        ```python
        from langchain_receiptedit import ReceiptEditCreateInvoiceTool

        tool = ReceiptEditCreateInvoiceTool()
        ```

    Invocation with args:
        ```python
        tool.invoke(
            {
                "number": "INV-1001",
                "seller": {"name": "Northwind Studio"},
                "buyer": {"name": "Contoso Ltd"},
                "items": [{"description": "Website design", "unit_price": 1200}],
                "tax_rate": 8.25,
                "due_date": "2027-01-31",
            }
        )
        ```

        ```python
        {"download_url": "https://receiptedit.com/api/v1/files/...", "expires_at": "...",
         "link_valid_for": "24 hours", "total": "1299.00 USD", ...}
        ```
    """

    name: str = "receiptedit_create_invoice"
    description: str = (
        "Make an invoice (or a quote, estimate, proforma invoice, credit note, "
        "purchase order or packing slip) as a PDF or PNG file and return a download "
        "link that works for 24 hours. Give the seller, the buyer, the items with "
        "prices, and optionally number, dates, tax rate, currency and notes. Totals "
        "and tax are worked out for you."
    )
    args_schema: type[BaseModel] = ReceiptEditCreateInvoiceInput
    _kind: str = "invoice"

    def _run(
        self,
        run_manager: CallbackManagerForToolRun | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Make the invoice."""
        return self._create(_dump(kwargs))


def _dump(arguments: dict[str, Any]) -> dict[str, Any]:
    """Turn validated pydantic values (parties, items) into plain JSON data."""
    result: dict[str, Any] = {}
    for key, value in arguments.items():
        if isinstance(value, BaseModel):
            result[key] = value.model_dump(exclude_none=True)
        elif isinstance(value, list):
            result[key] = [
                v.model_dump(exclude_none=True) if isinstance(v, BaseModel) else v for v in value
            ]
        else:
            result[key] = value
    return result


__all__ = [
    "ReceiptEditCreateInvoiceInput",
    "ReceiptEditCreateInvoiceTool",
    "ReceiptEditCreateReceiptInput",
    "ReceiptEditCreateReceiptTool",
    "ReceiptEditItem",
    "ReceiptEditParty",
    "ReceiptEditSalesTaxInput",
    "ReceiptEditSalesTaxTool",
    "ReceiptEditVATRateInput",
    "ReceiptEditVATRateTool",
]

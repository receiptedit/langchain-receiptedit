ReceiptEdit is a free receipt maker and invoice generator. This is its official LangChain integration.

# langchain-receiptedit

LangChain tools for [ReceiptEdit](https://receiptedit.com/receipt-maker). Give your agent a receipt maker, an invoice generator and tax rate lookups:

| Tool | What it does | Key needed |
| --- | --- | --- |
| `ReceiptEditCreateReceiptTool` | Makes a receipt (PDF or PNG) and returns a download link that works for 24 hours | yes (free) |
| `ReceiptEditCreateInvoiceTool` | Makes an invoice, quote, estimate, proforma invoice, credit note, purchase order or packing slip and returns a 24 hour download link | yes (free) |
| `ReceiptEditSalesTaxTool` | US sales tax by ZIP code (state and local parts) or by state | no |
| `ReceiptEditVATRateTool` | VAT, GST and sales tax rates by country, and by province or state where they differ | no |
| `ReceiptEditToolkit` | All four tools with one set of settings | |

The tools use the official [`receiptedit`](https://pypi.org/project/receiptedit/) Python client, which retries busy and rate limited answers and sends one idempotency key per document, so a retry never makes a second document.

## Installation

```bash
pip install -U langchain-receiptedit
```

Python 3.11 or newer.

## Credentials

The sales tax and VAT tools need no key. To make receipts and invoices, get a free API key at https://receiptedit.com/account/developer (300 documents a month) and set it:

```bash
export RECEIPTEDIT_API_KEY="re_live_..."
```

You can also pass `api_key="..."` to any tool or to the toolkit. `RECEIPTEDIT_BASE_URL` changes the API host (default `https://receiptedit.com`).

## Use the tools directly

```python
from langchain_receiptedit import ReceiptEditSalesTaxTool, ReceiptEditVATRateTool

ReceiptEditSalesTaxTool().invoke({"zip_code": "98101"})
# {"zip": "98101", "state": "Washington", "rate_pct": 10.55, "mixed": False, "accuracy": "zip_plus_4", ...}

ReceiptEditVATRateTool().invoke({"country": "CA", "region": "QC"})
# {"code": "QC", "name": "Quebec", "combined_rate": 14.975, "parts": [{"name": "GST", "rate": 5}, {"name": "QST", "rate": 9.975}], ...}
```

```python
from langchain_receiptedit import ReceiptEditCreateReceiptTool

receipt = ReceiptEditCreateReceiptTool().invoke({
    "seller": {"name": "Elm Street Bakehouse", "address": "5 Elm Street\nAustin, TX 78701"},
    "items": [
        {"description": "Sourdough loaf", "quantity": 2, "unit_price": 6.5},
        {"description": "Latte", "unit_price": 4.75},
    ],
    "tax_rate": 8.25,
    "payment_method": "Card",
})
print(receipt["download_url"])  # works for 24 hours
```

The receipt tool returns `download_url`, `expires_at`, `file_name`, `format`, `document_id`, `total` (for example `"19.21 USD"`), `totals` and `documents_left_this_month`. The invoice tool returns the same fields.

Fields that the tools do not name (for example `qr_code`, `custom_fields`, `logo` or `einvoice`) can be sent in `extra_fields`. Every field is listed in the [OpenAPI file](https://receiptedit.com/api/v1/openapi.json).

## Use them in an agent

```python
from langchain.agents import create_agent
from langchain_receiptedit import ReceiptEditToolkit

tools = ReceiptEditToolkit().get_tools()
agent = create_agent(model="claude-sonnet-4-6", tools=tools)

agent.invoke({"messages": [{
    "role": "user",
    "content": "Make a receipt for 2 sourdough loaves at $6.50 sold by Elm Street Bakehouse "
               "in Austin, TX 78701. Use the sales tax for that ZIP code.",
}]})
```

Without an API key, use `ReceiptEditToolkit(include_document_tools=False)` to give the agent only the two free lookups.

## Errors

API errors are returned to the model as text (for example `ReceiptEdit API error ZIP_NOT_FOUND: ...`), so the agent can fix its input and try again. Set `handle_tool_error=False` on a tool to raise `ToolException` instead.

## Data and attribution

Sales tax and VAT data is free for any use with a visible link to ReceiptEdit (https://receiptedit.com). Each answer has an `attribution` field. Sales tax by ZIP uses official state rate and boundary files; the answer says how exact it is in `accuracy`.

## Tests

```bash
pip install -e . pytest pytest-asyncio pytest-socket "langchain-tests>=1.2,<1.3"
pytest tests/unit_tests --disable-socket --allow-unix-socket
RECEIPTEDIT_LIVE=1 pytest tests/integration_tests   # free live calls, no key
```

## Links

- Receipt maker: https://receiptedit.com/receipt-maker
- Developer docs: https://receiptedit.com/developers
- API reference: https://receiptedit.com/api/v1/openapi.json
- Source: https://github.com/receiptedit/langchain-receiptedit
- Contact: hello@receiptedit.com

MIT License. Copyright (c) 2026 ReceiptEdit.

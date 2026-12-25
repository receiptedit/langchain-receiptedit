"""Shared helpers: build the ReceiptEdit client and turn its errors into tool errors."""

from __future__ import annotations

import re
import urllib.parse
from typing import Any

from langchain_core.tools import ToolException
from pydantic import SecretStr
from receiptedit import DocumentLink, ReceiptEdit, ReceiptEditError

DEFAULT_BASE_URL = "https://receiptedit.com"
KEY_URL = "https://receiptedit.com/account/developer"
USER_AGENT_SUFFIX = "langchain-receiptedit"

_COUNTRY_RE = re.compile(r"^[A-Za-z]{2}$")


def build_client(
    api_key: SecretStr | None,
    base_url: str | None,
    timeout: float,
) -> ReceiptEdit:
    """Make a ReceiptEdit client. An empty key stays empty (free endpoints only)."""
    key = api_key.get_secret_value() if api_key is not None else ""
    return ReceiptEdit(
        api_key=key,
        base_url=base_url or DEFAULT_BASE_URL,
        timeout=timeout,
    )


def tool_error(error: ReceiptEditError) -> ToolException:
    """Explain an API error in one line the model can act on."""
    text = f"ReceiptEdit API error {error.code}: {error.message}"
    if error.field:
        text += f" (field: {error.field})"
    if error.details:
        rules = "; ".join(
            str(item.get("message") or item.get("id") or item) for item in error.details[:5]
        )
        text += f" Rules: {rules}"
    if error.code in {"KEY_REQUIRED", "UNAUTHORIZED", "INVALID_KEY"} or error.status in {
        401,
        403,
    }:
        text += f" Get a free API key at {KEY_URL} and set RECEIPTEDIT_API_KEY."
    return ToolException(text)


def tax_rates(client: ReceiptEdit, country: str, region: str | None = None) -> Any:
    """GET /api/v1/tax-rates/{country}[/{region}]. No key needed.

    receiptedit 1.0.0 has no method for this endpoint yet, so the call goes
    through the client's own request helper (same retries and error mapping).
    """
    code = (country or "").strip()
    if not _COUNTRY_RE.match(code):
        msg = 'country must be a two-letter code, for example "DE", "GB" or "CA".'
        raise ReceiptEditError(msg, code="INVALID_INPUT", field="country")
    path = f"/api/v1/tax-rates/{urllib.parse.quote(code.upper(), safe='')}"
    if region and region.strip():
        path += "/" + urllib.parse.quote(region.strip(), safe="")
    return client._json("GET", path)


def link_summary(link: DocumentLink) -> dict[str, Any]:
    """The parts of a link answer an agent needs, without the raw body."""
    result: dict[str, Any] = {
        "download_url": link.download_url,
        "expires_at": link.expires_at,
        "link_valid_for": "24 hours",
        "file_name": link.file_name,
        "format": link.format,
        "document_id": link.document_id,
        "total": link.total,
        "totals": link.totals,
        "documents_left_this_month": link.remaining,
    }
    if link.pdf_download_url:
        result["pdf_download_url"] = link.pdf_download_url
    return {k: v for k, v in result.items() if v not in (None, "")}


def clean(value: Any) -> Any:
    """Drop None values from nested dicts and lists before sending them."""
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value

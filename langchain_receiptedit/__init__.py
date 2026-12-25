"""LangChain integration for ReceiptEdit, the free receipt maker and invoice generator.

Docs: https://receiptedit.com/developers
"""

from importlib import metadata

from langchain_receiptedit.toolkits import ReceiptEditToolkit
from langchain_receiptedit.tools import (
    ReceiptEditCreateInvoiceTool,
    ReceiptEditCreateReceiptTool,
    ReceiptEditSalesTaxTool,
    ReceiptEditVATRateTool,
)

try:
    __version__ = metadata.version(__package__ or "langchain_receiptedit")
except metadata.PackageNotFoundError:
    # Case where package metadata is not available.
    __version__ = ""
del metadata  # optional, avoids polluting the results of dir(__package__)

__all__ = [
    "ReceiptEditCreateInvoiceTool",
    "ReceiptEditCreateReceiptTool",
    "ReceiptEditSalesTaxTool",
    "ReceiptEditToolkit",
    "ReceiptEditVATRateTool",
    "__version__",
]

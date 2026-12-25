# LangChain docs: Integration listing issue (ready to file)

This is the only accepted route for a new package under 50,000 monthly downloads. Do not open a docs PR by hand: automation closes manual listing PRs and points to this form.

File it after `langchain-receiptedit` 0.1.0 is live on PyPI, from the `receiptedit` GitHub account:

https://github.com/langchain-ai/docs/issues/new?template=06-integration-submission.yml

## Title

```
[integration]: ReceiptEditToolkit
```

## Form fields

| Field | Value |
| --- | --- |
| Display or class name | `ReceiptEditToolkit` |
| Language | `Python` |
| Component type | `tools` |
| PyPI package name | `langchain-receiptedit` |
| npm package name | (leave empty) |
| Docs URL | `https://receiptedit.com/developers` (see note below) |
| Source repository | `receiptedit/langchain-receiptedit` |
| Capability flags | (leave empty; only used for chat models and vector stores) |
| Confirmation | tick "The package is already published on PyPI and/or npm." |

Short provider description (max 160 characters, factual, no marketing). Use this text (143 characters):

```
ReceiptEdit receipt maker and invoice generator: make receipts and invoices as PDF links, and look up US sales tax by ZIP and VAT or GST rates.
```

## Docs URL note

The listing row and the provider card both link the name to `docs_url`. LangChain prefers a partner docs page about the LangChain integration, then GitHub, then PyPI.

- Best: a LangChain section on ReceiptEdit's own site, for example `https://receiptedit.com/developers#langchain` (needs a small site change in a future release: install line, the four tools, one example; copy from the package README).
- Works today: `https://receiptedit.com/developers`.
- Fallback if a maintainer asks for integration-specific docs: `https://github.com/receiptedit/langchain-receiptedit#readme`.

## What happens next

A maintainer adds the `integration-run` label. Automation then opens a PR that adds the row below to `scripts/data/integration_external_docs.yaml` (under `python:` > `tools:`), a provider card in `all_providers.mdx`, and a downloads badge. It tags a maintainer and the issue author. Review that PR, do not open a second one, and do not tag maintainers repeatedly.

```yaml
  - name: ReceiptEditToolkit
    pypi: langchain-receiptedit
    docs_url: https://receiptedit.com/developers
```

The full guide in `langchain-docs-repo/src/oss/python/integrations/tools/receiptedit.mdx` and the provider page next to it are only for later: LangChain hosts a guide only after 50,000 monthly downloads or when maintainers mark an integration as featured. If that happens, open the hosted-guide PR with those two files and remove the YAML row in the same PR.

Sources (checked 2026-12-25):
- https://docs.langchain.com/oss/python/contributing/integrations-langchain
- https://docs.langchain.com/oss/python/contributing/publish-langchain#make-your-integration-discoverable
- https://github.com/langchain-ai/docs/blob/main/.github/ISSUE_TEMPLATE/06-integration-submission.yml
- https://github.com/langchain-ai/docs/blob/main/scripts/data/integration_external_docs.yaml

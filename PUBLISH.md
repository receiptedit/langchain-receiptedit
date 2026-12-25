# Publish langchain-receiptedit 0.1.0

Built and tested locally on 2026-12-25. Nothing has been published, pushed or filed.

## How LangChain lists third-party packages now (checked 2026-12-25)

- New integrations are not accepted as PRs to any `langchain-ai` repository. Publish your own PyPI package (`langchain-<name>`) from your own GitHub organization.
- To be listed in the LangChain docs (integrations tab, tools table, provider card), file an "Integration listing" issue in `langchain-ai/docs`. A maintainer adds the `integration-run` label and automation opens the docs PR. Manual listing PRs are closed by automation.
- A hosted guide page on docs.langchain.com is only for packages with 50,000+ monthly downloads or ones maintainers mark as featured. Until then the listing is a table row plus a provider card that link to our `docs_url`.

Sources: https://docs.langchain.com/oss/python/contributing/integrations-langchain and https://docs.langchain.com/oss/python/contributing/publish-langchain#make-your-integration-discoverable

Name check: `langchain-receiptedit` returned 404 on https://pypi.org/pypi/langchain-receiptedit/json on 2026-12-25 (free).

## 1. GitHub repository

Use the `receiptedit` GitHub account (token from the keyring, `GH_TOKEN` per command, never a personal account).

1. Create the public repository `receiptedit/langchain-receiptedit` with description "LangChain tools for ReceiptEdit, the free receipt maker and invoice generator" and homepage `https://receiptedit.com/receipt-maker`. Topics: `langchain`, `langchain-tools`, `receipt-maker`, `invoice-generator`, `sales-tax`, `vat`, `ai-agents`.
2. Push the contents of this folder to `main` (the `.gitignore` already leaves out `dist/`, `.venv/` and caches).
3. Create the environment `pypi` under Settings > Environments (no secrets needed).
4. Wait for the Test workflow to go green (Python 3.11 to 3.14, ruff, mypy, unit tests, free live tests).

## 2. PyPI trusted publishing (same as receiptedit-python)

1. Sign in to https://pypi.org as `receiptedit`.
2. Go to https://pypi.org/manage/account/publishing/ and add a pending publisher:
   - PyPI project name: `langchain-receiptedit`
   - Owner: `receiptedit`
   - Repository name: `langchain-receiptedit`
   - Workflow name: `publish.yml`
   - Environment name: `pypi`
3. On GitHub create the release `v0.1.0` (tag `v0.1.0`, title `0.1.0`, notes from `CHANGELOG.md`). The "Publish to PyPI" workflow builds, runs `twine check --strict` and uploads. No token is needed.
4. Check https://pypi.org/project/langchain-receiptedit/ (homepage link must show https://receiptedit.com/receipt-maker) and run `pip install langchain-receiptedit` in a scratch venv.

## 3. LangChain docs listing

After the package is live on PyPI, file the issue described in `docs/INTEGRATION-LISTING-ISSUE.md` from the `receiptedit` account:

https://github.com/langchain-ai/docs/issues/new?template=06-integration-submission.yml

- Title: `[integration]: ReceiptEditToolkit`
- Fields and the 160 character description are in `docs/INTEGRATION-LISTING-ISSUE.md`.
- Do not open a docs PR by hand. When automation opens the PR (after a maintainer adds `integration-run`), review it and answer questions there.
- LangChain's policy on AI-assisted contributions: say in the issue that the package was written with an AI assistant and that every example was run and tested (it was: see Test results below).

Optional, later: if the package passes 50,000 monthly downloads or maintainers mark it featured, open a hosted-guide PR to `langchain-ai/docs` with:

- `docs/langchain-docs-repo/src/oss/python/integrations/tools/receiptedit.mdx` (from LangChain's tools `TEMPLATE.mdx`)
- `docs/langchain-docs-repo/src/oss/python/integrations/providers/receiptedit.mdx`
- and remove the `ReceiptEditToolkit` row from `scripts/data/integration_external_docs.yaml` in the same PR.

PR title: `docs: add ReceiptEdit tools integration guide`
PR body:

```
Adds a hosted guide for langchain-receiptedit (ReceiptEdit receipt maker and invoice generator tools) and a provider page, and removes its external listing row.

- Package: https://pypi.org/project/langchain-receiptedit/
- Source: https://github.com/receiptedit/langchain-receiptedit
- Every code example was run against the live API. Written with help from an AI assistant and checked by hand.
```

## Optional: a LangChain section on receiptedit.com

The listing links to `docs_url`. LangChain prefers a partner page about the integration, so a short "LangChain" section on https://receiptedit.com/developers (anchor `#langchain`) is the best target. That is a site change for a future release; until then use `https://receiptedit.com/developers`.

## Test results (2026-12-25, Python 3.12.13, langchain-core 1.9.6, langchain-tests 1.2.0, receiptedit 1.0.0)

- `pytest tests/unit_tests --disable-socket --allow-unix-socket`: 64 passed (24 `ToolsUnitTests` standard tests for the 4 tools, 20 `ToolsIntegrationTests` standard tests run offline against a stand-in API, 19 behavior tests, 1 import test).
- `RECEIPTEDIT_LIVE=1 pytest tests/integration_tests`: 16 passed, 1 skipped (the document test needs `RECEIPTEDIT_TEST_KEY`; no key was used, no documents were made).
- `ruff check`, `ruff format --check`, `mypy --strict` (pydantic plugin): clean.
- `python -m build` and `twine check --strict`: passed (wheel has 5 package files).
- Built wheel installed in a fresh Python 3.11 venv with `langchain` 1.x: `create_agent` with a scripted model called `receiptedit_sales_tax` (live answer for ZIP 78701) and `receiptedit_create_receipt` (returned the "needs a free API key" message without a key).

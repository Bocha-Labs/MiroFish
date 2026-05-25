# PR Draft: feat: add Bocha Web Search integration

## Title

`feat: add Bocha Web Search integration`

## Summary

This PR integrates Bocha Web Search into MiroFish as a new Step 0 before the existing reality-seed upload flow.

Users can now:

- search web pages with Bocha Web Search
- select returned pages across multiple searches
- convert the selected `summary` field into `.txt` reality-seed files
- continue the existing graph build and simulation workflow without changing downstream steps

## Changes

### Backend

- add `BochaWebSearchService` to call `https://api.bocha.cn/v1/web-search`
- add `/api/bocha/search` API route
- support `query`, `freshness`, `count`, `include`, `exclude`
- always enable `summary=true`
- add error handling for `400`, `401`, `403`, `429`, `500`
- add exponential backoff retry for `429`
- log Bocha `log_id` and result metadata

### Frontend

- add Step 0 Bocha search panel on the home page
- allow users to input temporary `BOCHA_API_KEY` in the browser if backend env is not configured
- support repeated searches and cross-batch result selection
- convert selected search results into `.txt` `File` objects and append them to the existing upload list
- mark imported Bocha seeds in the upload area

### Docs

- add user-facing integration guide
- add `.env.example` entry for `BOCHA_API_KEY`
- add i18n strings for Chinese and English

## Files Added

- `backend/app/services/bocha_search.py`
- `backend/app/api/bocha.py`
- `backend/tests/test_bocha_search.py`
- `frontend/src/api/bocha.js`
- `frontend/src/components/BochaSearchPanel.vue`
- `docs/integrations/bocha-web-search.md`
- `docs/integrations/bocha-web-search-pr.md`

## Files Updated

- `backend/app/__init__.py`
- `backend/app/api/__init__.py`
- `backend/app/config.py`
- `backend/pyproject.toml`
- `.env.example`
- `frontend/src/views/Home.vue`
- `locales/zh.json`
- `locales/en.json`

## Test Results

### Automated

```bash
cd backend && uv run pytest tests/test_bocha_search.py
```

Result:

```text
5 passed in 0.34s
```

```bash
cd frontend && npm run build
```

Result:

```text
vite build completed successfully
```

### Local Runtime Verification

- confirmed existing backend health endpoint returns `status: ok`
- confirmed homepage renders the new Step 0 Bocha panel at `http://localhost:3002/`
- confirmed `/api/bocha/search` returns localized `401` error when no API key is configured

Note:

- full external Bocha search success verification still requires a valid `BOCHA_API_KEY`

## Screenshot

- UI screenshot path: `/var/folders/34/hlw6nq_95kl301jsd26xr9s40000gn/T/trae/screenshots/mirofish-bocha-step0-home.png`

## Usage

1. set `BOCHA_API_KEY` in `.env`, or enter it in the Step 0 panel
2. search for web pages
3. select desired results with non-empty `summary`
4. add them into reality seeds
5. continue with ontology generation and graph build as before

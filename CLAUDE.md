# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Overview

Partner Basecamp session materials organized across two days. The repo mixes two distinct types of content:

- **`day1/01_inventory-management/`** — The only full-stack application (Vue 3 + FastAPI). This is the Claude Code workshop build-along with its own detailed CLAUDE.md files per layer.
- **All other folders** — Python Jupyter notebooks (`.ipynb`) for individual build-along exercises. No servers to run; each notebook is self-contained and requires an `ANTHROPIC_API_KEY`.

## day1/01_inventory-management — Full-Stack App

### Running Servers

```bash
# One-command (macOS/Linux only)
./scripts/start.sh

# Backend (port 8001)
cd server && uv run python main.py

# Frontend (port 3000)
cd client && npm install && npm run dev
```

API docs auto-generated at `http://localhost:8001/docs`.

### Running Tests

```bash
# All tests (51 total)
cd tests && uv run pytest -v

# Single test file
cd tests && uv run pytest backend/test_inventory.py -v

# Single test
cd tests && uv run pytest backend/test_inventory.py::TestInventoryEndpoints::test_get_all_inventory -v

# With coverage
cd tests && uv run pytest --cov=../server --cov-report=html
```

### Architecture

**Stack:** Vue 3 (Composition API) + Vite → FastAPI → in-memory mock data (no database)

**Data flow:** Filters selected in Vue → `client/src/api.js` sends query params → FastAPI filters in-memory Python lists → Pydantic validates response → Vue computed properties derive display values from raw refs.

**Filter system:** 4 global filters (Time Period, Warehouse, Category, Order Status) apply across all views. Shared filter state lives in `client/src/composables/useFilters.js`. Not all filters apply to all endpoints — inventory has no time dimension; demand/backlog have no filters at all.

**Mock data:** JSON files in `server/data/` are loaded into module-level variables in `server/mock_data.py` at startup and held in memory. Changes don't persist across restarts. Pydantic models in `server/main.py` must match the JSON structure.

**Key file locations:**
- Views: `client/src/views/*.vue` (Dashboard, Inventory, Orders, Demand, Backlog, Spending, Reports)
- API client: `client/src/api.js`
- Filter composable: `client/src/composables/useFilters.js`
- Backend endpoints + Pydantic models: `server/main.py`
- Data source: `server/mock_data.py` + `server/data/*.json`
- Tests: `tests/backend/` (pytest + FastAPI TestClient via `conftest.py` fixture)

**Revenue goals (hardcoded business logic):** $800K/month single month, $9.6M YTD all months.

## Jupyter Notebook Exercises

All other exercises run as notebooks. Pattern is identical across all of them:

```bash
export ANTHROPIC_API_KEY=your_key_here
cd day1/02_developer-platform   # (or whichever folder)
jupyter notebook <NotebookName>.ipynb
```

| Folder | Notebook | Topic |
|---|---|---|
| `day1/02_developer-platform` | `Developer_Platform.ipynb` | Agentic tool-use loop with Claude API |
| `day1/03_prompt-rescue` | `Prompt_Rescue_solo.ipynb` | Prompt debugging with built-in eval harness |
| `day1/04_diagnosing-ai-problems` | _(read-only, no notebook)_ | Diagnose agent failures from traces/prompts |
| `day2/01_evals` | `Building_an_Eval.ipynb` | Eval harness design for AI agents |
| `day2/02_inference-optimization` | `Inference_Optimization.ipynb` | TTFT/TTC/OTPS benchmarking + prompt caching |
| `day2/03_context-engineering` | `Context_Engineering.ipynb` | Context length degradation experiments |
| `day2/04_agent-build-hackathon` | `Agent_Engineering_Challenge.ipynb` | Multi-step RFP-response agent |

`day1/04_diagnosing-ai-problems` has no code — it's a read-and-diagnose exercise using PDFs, system prompts, tool schemas, and execution traces in that folder.

# Lead Prioritization Engine

Lead Prioritization Engine is a rules-based prototype for triaging inbound leads into sales-qualified leads, review-needed leads, and routed-away requests. It highlights profile-specific handoff readiness, pipeline surfaced, sorting time saved, and generates a clean lead handoff.

Construction is the primary validated demo use case in this repo. The SaaS profile is included as an alternate, experimental ICP demo that shows how the same framework can adapt to different scoring signals and handoff requirements. This is not a universal lead scoring platform.

## Run It Locally

Start the backend and frontend in two terminals.

Backend, from the project root:

```bash
python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

Frontend, from the project root:

```bash
cd frontend
npm install
npm run dev -- --port 5173
```

After the first setup, `npm install` usually does not need to be rerun every time.

Open:

```text
http://127.0.0.1:5173
```

## Current Architecture

- `backend/` contains the FastAPI API, scoring wrappers, call-plan generation endpoint, and export endpoint
- `frontend/` contains the Vite + React UI
- `dashboard.py` remains as the legacy Streamlit reference
- `configs.py` and `lead_quality_analyzer.py` preserve scoring and profile behavior

The React frontend is now the preferred experience. The backend remains the source of truth for scoring, routing, and exports.
Future direction: see [ROADMAP.md](./ROADMAP.md) for the Lead Quality Diagnostic Engine expansion.

## Project Structure

```text
backend/
  api.py
  lead_engine.py
  call_plan.py
  schemas.py
frontend/
  src/
    App.jsx
    api.js
    components/
    styles.css
dashboard.py
configs.py
lead_quality_analyzer.py
```

## Prerequisites

- Python 3.x
- Node.js and npm
- Python packages used by the project, including `fastapi`, `uvicorn`, `pandas`, `openpyxl`, and `pydantic`
- Frontend dependencies installed from `frontend/package.json` with `npm install`

There is no `requirements.txt` or `pyproject.toml` in this repo, so install the Python packages into your own virtual environment using the tooling you already prefer.

If you use a virtual environment, activate it before installing Python packages.

## First-Time Setup

1. Create and activate a Python virtual environment if you use one.
2. Install the Python packages the project relies on.
3. Install the frontend dependencies:

```bash
cd frontend
npm install
```

## How the App Works

1. Start the backend.
2. Start the frontend.
3. Open `http://127.0.0.1:5173`.
4. Leave the upload empty to use demo data.
5. Choose an ICP profile.
6. Review the `Route to Sales` queue.
7. Select a lead to view the selected lead brief.
8. Generate the lead handoff.
9. Export the scored CSV.
10. Upload a CSV or XLSX file to score a real batch.

## API Endpoints

- `GET /api/health` - health check that returns `{"status":"ok"}`
- `GET /api/demo?profile=construction` - load the construction demo batch
- `GET /api/demo?profile=saas` - load the SaaS demo batch
- `POST /api/score` - score an uploaded CSV or XLSX file, or score demo data when no file is attached
- `POST /api/call-plan` - generate the lead handoff from the full worklist
- `POST /api/export` - export the scored worklist as CSV
- `GET /api/assumptions` - return default business assumptions for the selected profile

## Basic Workflow

- Start the backend
- Start the frontend
- Open the frontend URL
- Leave the file upload empty to use demo data
- Choose the construction profile for the primary validated demo, or SaaS for the alternate experimental demo
- Review the `Route to Sales` queue first
- Select a lead to inspect the lead brief
- Generate a lead handoff when you are ready to hand off the batch
- Export the scored CSV for downstream use
- Upload a CSV or XLSX file when you want to score a real batch instead of demo data

## Validation / Smoke Tests

Run backend syntax checks:

```bash
python -m py_compile configs.py dashboard.py lead_quality_analyzer.py backend/api.py backend/call_plan.py backend/lead_engine.py backend/schemas.py
```

Build the frontend:

```bash
cd frontend
npm install
npm run build
```

Expected demo counts:

- Construction: 40 leads, 15 sales-qualified, 11 needs review, 14 routed away, 12 handoff-ready
- SaaS: 40 leads, 14 sales-qualified, 9 needs review, 17 routed away, 14 handoff-ready

## Troubleshooting

- Backend port already in use: stop the process listening on `127.0.0.1:8000`, then restart `python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000`
- Frontend port already in use: stop the process listening on `127.0.0.1:5173`, then rerun `npm run dev -- --port 5173`
- Frontend cannot reach backend: confirm the backend is running on `http://127.0.0.1:8000` and that the frontend is still using the same API base URL
- `npm install` needed: run it once inside `frontend/` after cloning or after dependency changes
- Stale dev server: stop the old Vite or uvicorn process and restart both services cleanly
- CSV/XLSX upload issues: confirm the file has the expected lead columns and that the file extension is `.csv` or `.xlsx`
- Log files: `frontend/vite.log` or `frontend/vite.err.log` can be deleted after stopping the dev server if they exist

## Legacy Streamlit Note

`dashboard.py` is still present as the original Streamlit reference, but the current preferred app experience is the React frontend backed by FastAPI and Vite.

## Development Notes

- Do not change scoring or routing logic unless you intentionally want to update the model
- Backend logic is the source of truth for scoring and exports
- Frontend work should focus on presentation and workflow
- No database or persistent state is used by design

## Helpful Context

The construction profile uses a square-footage pipeline model and remains the main validated workflow. The SaaS profile uses an average deal value model and exists as an alternate experimental ICP example. Both profiles are driven by the shared rules engine in `configs.py` and `lead_quality_analyzer.py`.


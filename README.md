# KhetSetu

KhetSetu helps NGO and anganwadi field agents record farmers' land, costs and
income. AI agents then send season advice and scheme alerts, answer farming
questions and show which crop made a profit.

## Status

Early development. The requirements are in
[docs/requirements/SRS.md](docs/requirements/SRS.md). Setup and usage
instructions will be added once the first phase is complete.

## Stack

Python, FastAPI, Streamlit, LangGraph, Google Gemini and PostgreSQL.

## Run it (Phase 1)

Needs Python 3.11+ and a PostgreSQL server.

```
python -m venv .venv
.venv\Scripts\activate
pip install fastapi "uvicorn[standard]" "sqlalchemy[asyncio]" asyncpg alembic pydantic pydantic-settings httpx streamlit pypdf langgraph langchain-google-genai pytest pytest-asyncio ruff
pip install -e shared
copy .env.example .env
```

Fill `.env` (database URLs, `JWT_SECRET`, `INTERNAL_API_KEY`, service URLs (`CORE_SERVICE_URL`, `AI_SERVICE_URL`), `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TTS_MODEL`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`). Create two empty databases, one for the app and one for tests.

Voice: the chatbot can take a spoken question (recorded in the browser) and speak the reply. `GEMINI_TTS_MODEL` must name a Gemini text-to-speech model (its name contains `-tts`). Leave it empty and spoken replies are skipped; text replies still work.

```
cd services/core-service
python -m alembic upgrade head
python -m app.cli.seed_admin
python -m uvicorn app.main:create_app --factory --port 8001

cd services/ai-orchestrator
python -m alembic upgrade head
python -m uvicorn app.main:create_app --factory --port 8002

cd services/gateway
python -m uvicorn app.main:create_app --factory --port 8000

cd frontend
python -m streamlit run app/main.py
```

## Daily jobs

```
cd services/core-service
python -m app.cli.run_daily
```

Sends season reminders (30 days and 7 days before a season, set by `REMINDER_DAYS_BEFORE` and `SECOND_REMINDER_DAYS_BEFORE`) and checks farmers against live schemes. Run it once a day from Windows Task Scheduler or cron. Running it again sends nothing twice.

## Checks

```
python scripts/run_checks.py
```

Runs ruff, the size limits (function 50 lines, class 200, file 400) and every test suite. Repository tests use `TEST_DATABASE_URL` and are skipped when it is empty.

# KhetSetu

KhetSetu is a farm-data system for NGO and anganwadi field agents. Agents record
each farmer's land, crops, costs and income. The system turns those records into
a balance sheet per farmer, matches farmers to government schemes, sends season
reminders, and lets farmers ask questions in plain language, by typing or by
voice, in English or Hindi.

The full requirements are in [docs/requirements/SRS.md](docs/requirements/SRS.md).
The design is in [docs/architecture/ARCHITECTURE.md](docs/architecture/ARCHITECTURE.md)
and the phase plans are in [docs/plan/](docs/plan/).

## Contents

- [What it does](#what-it-does)
- [Who uses it](#who-uses-it)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Repository layout](#repository-layout)
- [Setup](#setup)
- [Configuration](#configuration)
- [Running the app](#running-the-app)
- [Daily jobs](#daily-jobs)
- [Using the app](#using-the-app)
- [Voice](#voice)
- [Safety limits](#safety-limits)
- [Development](#development)
- [Known gaps](#known-gaps)

## What it does

- **Farmer records.** Register a farmer, then record their fields, crop cycles,
  expenses and income.
- **Chat entry.** A field agent types or speaks a record, for example
  "Expense for farmer Ramesh: 500 rupees for seed". The assistant reads it,
  shows what it understood, and saves only after the agent answers Yes.
- **Balance sheet.** Income, expenses and profit per farmer, per field and per
  crop, with a choice of how shared costs are split.
- **Schemes.** An admin adds a government scheme (typed or read from a PDF) and
  its eligibility rules. Farmers who qualify are matched and told.
- **Reminders and inbox.** Season reminders go out 30 days and 7 days before a
  season starts. Reminders and scheme alerts arrive in each user's inbox.
- **Farmer chatbot.** Farmers ask farming and money questions and get an answer
  grounded in their own records. Replies to spoken questions are spoken.
- **Corrections.** Records are never deleted. A mistake is cancelled with a
  reason, and the original stays in the audit trail.

## Who uses it

| Role | Can do |
|---|---|
| **Farmer** | See their own money summary, ask the chatbot, read their inbox |
| **Field agent** | Register farmers, add and correct their records (form or chat), view their farmers, see balance sheets, check scheme matches |
| **Admin** | Create field agents, manage crops, seasons and the cost-sharing setting, add and approve schemes |

Farmers sign in with phone number and PIN. Agents and the admin sign in with a
username and password.

## Architecture

Four services plus a shared package. Services never import each other. They
talk over typed HTTP, and each service owns its own PostgreSQL schema.

```
Streamlit frontend (8501)
        |
     gateway (8000)         auth, rate limit, size limits, request id
      /       \
core-service   ai-orchestrator
   (8001)         (8002)
 schema core     schema ai
      \            /
       PostgreSQL
```

| Service | Job |
|---|---|
| `frontend` | Streamlit screens. Talks only to the gateway. |
| `gateway` | Single entry point. Checks the login token, applies rate and size limits, forwards to the right service, and adds a request id to every call. |
| `core-service` | Farmers, fields, crop cycles, expenses, incomes, master data, balance sheet, schemes, notifications and reminders. |
| `ai-orchestrator` | The LangGraph agents: supervisor, data entry, balance sheet, scheme rules and the farmer chatbot. Also voice transcription and speech. |
| `shared/khetsetu_shared` | Request and response contracts, the internal HTTP client, logging and common errors. |

Rules the code follows:

- Layers are router, then service, then repository. Only repositories touch the
  database.
- Services receive their dependencies (repositories, clients, the LLM client)
  instead of creating them.
- Domain errors are raised by services and turned into HTTP responses in one
  central handler.
- Database connections are opened per request and closed straight after.
  Nothing holds a connection while waiting for the AI model or another service.

### How a chat message flows

1. The frontend sends the message to the gateway.
2. The gateway checks the token and forwards it to the AI service.
3. For a farmer the message goes straight to the chatbot. For staff, a
   supervisor decides whether it is a record to add or a money question.
4. A data-entry message becomes a draft. The agent sees it and answers Yes or
   No. Only Yes saves it, through the core service.
5. Staff messages outside farmer records and accounts are politely refused.

## Tech stack

| Area | Choice |
|---|---|
| Language | Python 3.11+ |
| API | FastAPI, uvicorn |
| UI | Streamlit |
| Agents | LangGraph |
| Model | Google Gemini through `langchain-google-genai` |
| Database | PostgreSQL, SQLAlchemy 2 (async), asyncpg, Alembic |
| Config and contracts | pydantic, pydantic-settings |
| HTTP client | httpx |
| PDF text | pypdf |
| Tests and lint | pytest, pytest-asyncio, ruff |

Passwords and PINs are hashed with `hashlib.scrypt`. Login tokens are HS256 JWTs
built from the standard library.

## Repository layout

```
frontend/                Streamlit app (views, controllers, API clients)
services/
  gateway/               entry point service
  core-service/          records, money, schemes, notifications (+ Alembic)
  ai-orchestrator/       agents, prompts, voice (+ Alembic)
shared/                  khetsetu_shared package
scripts/                 run_checks.py, check_limits.py
tests/                   tests for the scripts
docs/                    requirements, architecture, phase plans
```

Inside a service: `api/` (routers), `services/`, `repositories/`, `models/`,
`domain/` (errors and rules), `core/` (config, logging) and `container.py`
(wiring). The AI service also has `agents/`, `llm/`, `prompts/` and `tools/`.

## Setup

You need Python 3.11 or newer and a running PostgreSQL server.

1. Create two empty databases: one for the app and one for tests.
2. Create a virtual environment and install the packages.

```
python -m venv .venv
.venv\Scripts\activate
pip install fastapi "uvicorn[standard]" "sqlalchemy[asyncio]" asyncpg alembic pydantic pydantic-settings httpx streamlit pypdf langgraph langchain-google-genai pytest pytest-asyncio ruff
pip install -e shared
```

3. Copy the environment template and fill it in.

```
copy .env.example .env
```

## Configuration

All settings come from `.env` in the project root. `.env` is git-ignored. Never
commit it.

| Variable | Meaning |
|---|---|
| `DATABASE_URL` | Async PostgreSQL URL for the app database |
| `TEST_DATABASE_URL` | Separate database for repository tests. Leave empty to skip them. |
| `JWT_SECRET` | Secret that signs login tokens |
| `INTERNAL_API_KEY` | Shared key the gateway uses when calling the other services |
| `CORE_SERVICE_URL` | Where the gateway finds the core service, for example `http://127.0.0.1:8001` |
| `AI_SERVICE_URL` | Where the gateway finds the AI service, for example `http://127.0.0.1:8002` |
| `GATEWAY_URL` | Where the frontend finds the gateway, for example `http://127.0.0.1:8000` |
| `GEMINI_API_KEY` | Google Gemini API key |
| `GEMINI_MODEL` | Gemini model used for chat and reading entries |
| `GEMINI_TTS_MODEL` | Gemini text-to-speech model for spoken replies. Its name contains `-tts`. Leave empty to turn spoken replies off. |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD` | The first admin account, created by the seed command |

Optional tuning values (rate limits, timeouts, page size, reminder days) have
defaults and are described in each service's `core/config.py`.

## Running the app

Start the services in this order, each in its own terminal, from the project
root with the virtual environment active.

```
cd services/core-service
python -m alembic upgrade head
python -m app.cli.seed_admin
python -m uvicorn app.main:create_app --factory --port 8001
```

```
cd services/ai-orchestrator
python -m alembic upgrade head
python -m uvicorn app.main:create_app --factory --port 8002
```

```
cd services/gateway
python -m uvicorn app.main:create_app --factory --port 8000
```

```
cd frontend
python -m streamlit run app/main.py
```

Open http://localhost:8501. The gateway's API docs are at
http://localhost:8000/docs.

## Daily jobs

```
cd services/core-service
python -m app.cli.run_daily
```

This sends season reminders (30 days and 7 days before a season, set by
`REMINDER_DAYS_BEFORE` and `SECOND_REMINDER_DAYS_BEFORE`) and checks farmers
against live schemes. Run it once a day from Windows Task Scheduler or cron.
Running it again the same day sends nothing twice.

## Using the app

### Field agent

| Screen | Use it to |
|---|---|
| Home | See who you are signed in as |
| Register a farmer | Create a farmer with name, phone, PIN, land and category |
| Add records | Pick a farmer, then add a field, crop cycle or expense. Use **Quick entry** (type or speak, with an example for each kind) or the **Forms** tab. |
| My farmers | Read a farmer's profile, fields, crop cycles, expenses and income. Use **Correct a mistake** to cancel a wrong record with a reason. |
| Balance sheet | See income, expenses and profit for a farmer |
| Schemes | See schemes and which of your farmers match |
| Inbox | Read reminders and alerts |

In Quick entry the chosen farmer and record kind are added to your message for
you, so nothing is missed. Income is entered through the Forms tab. Registering
a farmer is not done by chat, so a PIN never ends up in chat history.

### Farmer

| Screen | Use it to |
|---|---|
| My money | See your income, expenses and profit |
| Ask | Ask the chatbot about farming or your own money, by text or voice |
| Inbox | Read reminders and scheme alerts |

### Admin

| Screen | Use it to |
|---|---|
| Field agents | Create and manage field agent accounts |
| Master data | Maintain the list of crops, the season calendar, and the cost-sharing setting. Wrong entries are fixed with **Correct a mistake**. |
| Schemes | Add a scheme (typed or from a PDF), set who can get it, and approve it |

A new scheme starts as a draft. Only approved schemes are used for matching.

## Voice

The chat box has a microphone button. Press it, speak, and send.

1. The browser records audio and sends it with the request.
2. The AI service turns the speech into text with Gemini.
3. The text goes through the same chat flow as a typed message.
4. The reply is turned into speech with the model in `GEMINI_TTS_MODEL`.

A typed message gets a text reply and a spoken message gets a spoken reply. A
voice message never confirms a save. If speech cannot be produced (the model is
unset, busy or rate limited), the reply is shown as text with a short notice.
**Clear chat** empties the conversation.

## Safety limits

The gateway protects the system from overload and misuse:

- A rate limit per client, and a stricter one on login
- A request body limit of 1 MiB
- A maximum message length
- A timeout on every request and on every call to another service
- A maximum page size for lists
- A cap on how many AI calls run at the same time. When it is full the caller
  gets a clear "busy" answer instead of waiting.

Every request carries a request id that appears in the logs of all services.
Secrets are never logged.

## Development

```
python scripts/run_checks.py
```

This runs ruff, the size limits, and every test suite.

Code rules: functions up to 50 lines, classes up to 200 lines, files up to 400
lines (`scripts/check_limits.py`), type hints everywhere, no `print` (ruff rule
`T20`). The Gemini model is always mocked in tests. Repository tests use
`TEST_DATABASE_URL`.

Git: one branch per phase named `feature/p<phase>-<name>`, small Conventional
Commits, merged into `dev`. `main` receives `dev` through a pull request.

## Known gaps

- Spoken replies depend on a Gemini speech model. Free keys are rate limited, so
  replies often fall back to text.
- The browser microphone and audio autoplay are not covered by automated tests.
- Not built yet: a reminder for expiring schemes, a knowledge-document library
  for the chatbot, income entry by chat, and farmer registration by chat.

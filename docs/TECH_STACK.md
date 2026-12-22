# Tech Stack

| Area | Choice | Notes |
|---|---|---|
| Language | Python 3.12 (3.11+ supported) | |
| API | FastAPI, uvicorn | one app per service |
| UI | Streamlit | talks only to the gateway |
| Agents | LangGraph | from Phase 3; interrupt for the Yes/No step |
| LLM | Google Gemini via `langchain-google-genai` | model name from `GEMINI_MODEL`; behind an `LlmClient` interface so another provider can be added without touching agents |
| Database | PostgreSQL | one schema per service |
| ORM and driver | SQLAlchemy 2 (async), asyncpg | `NullPool`, `async with` sessions |
| Migrations | Alembic | per data-owning service |
| Config | pydantic-settings | read from `.env` |
| HTTP client | httpx | service-to-service and Streamlit client |
| Tests | pytest, pytest-asyncio | Gemini always mocked; repositories tested on a separate PostgreSQL database |
| Lint | ruff (rule `T20` bans `print`) | |
| Size limits | `scripts/check_limits.py` | function 50 lines, class 200, file 400 |

## Written in-house (no library)

- Password and PIN hashing: `hashlib.scrypt` from the standard library.
- JWT HS256 encode and verify: `hmac`, `base64`, `json`.
- Rate limiter, request body size limit and request id propagation: small classes in the gateway and `shared`.

## Added after asking

Nothing beyond the stack given in the brief. Later phases may need `pypdf` (scheme PDFs), `langgraph-checkpoint-postgres` (paused chats) and a scheduler (APScheduler or a hand-written loop); each will be confirmed with the owner before it is added.

## Environment variables

`DATABASE_URL`, `TEST_DATABASE_URL`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `JWT_SECRET`, `INTERNAL_API_KEY`, plus service URLs and limits. See `.env.example`.

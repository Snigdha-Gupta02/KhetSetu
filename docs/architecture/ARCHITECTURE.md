# KhetSetu Architecture

Source of truth for features: [SRS](../requirements/SRS.md). Phase details: [docs/plan](../plan/).

Core rule: **AI agents read and write language; plain code saves data and does every calculation.**

## 1. System context

```mermaid
flowchart LR
    Farmer([Farmer]) --> UI
    Agent([Field agent]) --> UI
    Admin([Admin]) --> UI
    UI[Streamlit frontend] -->|HTTP| GW[Gateway]
    GW -->|HTTP| CORE[core-service]
    GW -->|HTTP| AI[ai-orchestrator]
    AI -->|HTTP tools| CORE
    AI -->|API| LLM[(Google Gemini)]
    CORE --> PG[(PostgreSQL schema core)]
    AI --> PGAI[(PostgreSQL schema ai)]
```

## 2. Services

| Service | Responsibility | Owns | Phase |
|---|---|---|---|
| `frontend` | Streamlit pages per role. Talks only to the gateway. | nothing | 1 onward |
| `gateway` | Public API, JWT issue and check, coarse role check, rate limits, body and input limits, timeouts, routing, LLM concurrency cap. | no data | 1 onward |
| `core-service` | The "plain code" layer: users, farmers, fields, expenses, incomes, schemes, eligibility, profit maths, notifications and channels, audit log. | schema `core` | 1 onward |
| `ai-orchestrator` | Supervisor and five agents (LangGraph), Gemini calls, daily scheduler, chat memory, agent logs. Reads and writes domain data only through core-service HTTP tools. | schema `ai` | 3 onward |
| `shared` | Contracts and utilities used by 2+ services: error classes and mapping, request id, logging setup, role enum, DTOs. No business logic. | nothing | 1 onward |

Why `core-service` exists: the SRS requires plain code to save data and to calculate profit and eligibility, and says no AI agent touches the database. A separate service enforces that physically: the orchestrator can only call listed HTTP tools.

Services never import each other's code. They share only `shared/` and talk over typed HTTP. Internal calls carry `X-Internal-Key` (service secret), `X-Request-ID`, and the acting user (`X-Actor-Id`, `X-Actor-Role`) set by the gateway after it verifies the JWT.

## 3. Data model

One PostgreSQL database, one schema per service, one DB role per schema. Every table also has `id` (UUID), `created_by`, `created_at`, `voided_at`, `void_reason` (ACC-4: nothing is hard-deleted).

```mermaid
erDiagram
    users ||--o{ farmers : "agent_id"
    farmers ||--o{ fields : has
    fields ||--o{ crop_cycles : has
    crops ||--o{ crop_cycles : planted
    crop_cycles ||--o{ incomes : earns
    farmers ||--o{ expenses : pays
    fields |o--o{ expenses : "optional"
    crop_cycles |o--o{ expenses : "optional"
    schemes ||--o| scheme_rules : has
    schemes ||--o{ scheme_matches : yields
    farmers ||--o{ scheme_matches : matched
    farmers ||--o{ agent_tasks : asks
    users ||--o{ notifications : receives
    farmers ||--o{ notifications : receives

    users { uuid id string username string password_hash enum role }
    farmers { uuid id string name string phone string pin_hash string village string district string state enum language int age string gender string social_category string land_ownership decimal total_land_acres decimal annual_income uuid agent_id }
    fields { uuid id uuid farmer_id string name decimal area_acres string soil string irrigation }
    crops { uuid id string name string family array suitable_seasons array suitable_soils string water_need int duration_days }
    season_calendar { uuid id enum name int year date start_date date end_date }
    crop_cycles { uuid id uuid field_id uuid crop_id enum season int year date sowing_date decimal area_acres string status }
    expenses { uuid id uuid farmer_id uuid field_id uuid cycle_id enum category string item decimal quantity string unit decimal amount date date date expiry_date }
    incomes { uuid id uuid cycle_id uuid crop_id enum type decimal quantity string unit decimal price decimal amount string buyer date date }
    schemes { uuid id string name enum level string state text description date deadline string link text source_text enum status }
    scheme_rules { uuid id uuid scheme_id array states decimal min_land decimal max_land array crops array categories string gender int min_age int max_age decimal max_income array documents text benefit }
    scheme_matches { uuid id uuid scheme_id uuid farmer_id enum result json reasons array missing_fields }
    notifications { uuid id uuid recipient_id enum recipient_kind enum type enum language text text string event_key enum status }
    agent_tasks { uuid id uuid farmer_id uuid field_agent_id text question enum status }
    audit_log { uuid id uuid user_id string action string entity enum source }
    chat_threads { uuid id uuid owner_id string owner_kind }
    chat_messages { uuid id uuid thread_id uuid user_id string role string agent_name text text }
    agent_logs { uuid id string agent_name json tools_called json input json result }
    pending_actions { uuid id uuid thread_id json payload string status }
```

Notes:

- `notifications.recipient_id` points to either a `users` row (agent) or a `farmers` row; `recipient_kind` says which. This is the SRS `user_id` field, made explicit because farmers are not in `users`.
- `chat_messages.user_id` and `chat_threads.owner_id` hold ids from `core`; the `ai` schema stores them as plain UUIDs with no foreign key (no cross-schema reads).
- Profit and loss are never stored. Season calendar and farmer language values are enums; states come from a code constant.
- `pending_actions` (Phase 3) holds a summary awaiting Yes or No. LangGraph also keeps its own checkpoint tables in `ai`.

### Table ownership

| Schema | Tables |
|---|---|
| `core` | users, farmers, fields, crops, season_calendar, crop_cycles, expenses, incomes, schemes, scheme_rules, scheme_matches, notifications, agent_tasks, audit_log, app_settings |
| `ai` | chat_threads, chat_messages, agent_logs, pending_actions, LangGraph checkpoint tables |

### Indexes

| Table | Index | Reason |
|---|---|---|
| users | unique `username` | login |
| farmers | unique `phone`; `agent_id` | login; assigned-farmer lists |
| fields | `farmer_id` | farmer detail |
| crop_cycles | `field_id`; `(season, year)` | reminders; reports |
| expenses | `(farmer_id, date)`; `(farmer_id, category, amount, date)` | reports; duplicate warning |
| incomes | `cycle_id` | reports |
| notifications | unique `(recipient_id, event_key)`; `(recipient_id, status)` | NTF-6; unread count |
| scheme_matches | unique `(scheme_id, farmer_id)` | one match per pair |
| chat_messages | `(thread_id, created_at)` | history |

Voided rows are excluded by `voided_at IS NULL` in every repository query.

### Migration strategy

Alembic per data-owning service (`services/core-service/migrations`, later `services/ai-orchestrator/migrations`), each with its own `alembic_version` table inside its own schema. Migrations run as an explicit step, never at app start. Raw SQL only through bound parameters. Tests run migrations against `TEST_DATABASE_URL`.

## 4. LangGraph agent graph (Phase 3 onward)

```mermaid
flowchart TD
    START([chat message + role]) --> SUP{Supervisor: classify intent, check role}
    SUP -->|farm question| BOT[Farmer chatbot]
    SUP -->|record data| DE[Data entry agent]
    SUP -->|income or profit| BAL[Balance sheet agent]
    SUP -->|add scheme| SCH[Scheme matching agent]
    SUP -->|no fit or not allowed| REFUSE[Polite refusal]
    DE --> CONFIRM{{interrupt: summary, Yes or No}}
    CONFIRM -->|Yes| SAVE[core-service write tool]
    CONFIRM -->|No| DISCARD[Nothing saved]
    BAL --> CALC[core-service profit tool]
    SCH --> PROPOSE[Proposed rules, saved as DRAFT]
    BOT --> END([reply])
    SAVE --> END
    DISCARD --> END
    CALC --> END
    PROPOSE --> END
    REFUSE --> END
    SCHED[Daily scheduler] --> REM[Season reminder agent]
    SCHED --> SCH
    REM --> NOTIFY[core-service notification tool]
```

Role routing (SUP-2): farmer reaches the chatbot only; field agent reaches data entry, balance sheet, scheme (adding) and chatbot; admin reaches all. The role comes from the verified token, never from the message text.

**Graph state** (Pydantic): `thread_id`, `user_id`, `role`, `language`, `messages`, `intent`, `target_agent`, `extracted` (validated entry draft), `summary`, `confirmed` (None, True or False), `error`.

**Errors, retries, timeouts**

- Gemini call: timeout from settings; one retry on transient errors; on failure raise `LlmError`, user is told to retry, nothing is saved (NFR-4).
- Extraction: validate with Pydantic; invalid result retries once, then asks the user one question (NFR-3).
- Tool calls to core-service: timeout from settings; failure raises `UpstreamServiceError`; no retry on writes (a retry could double-save).
- No database session or transaction is open during a Gemini call or an HTTP call to another service.
- Every agent call is written to `agent_logs` (SUP-5).

## 5. Main request sequence (data entry by chat)

```mermaid
sequenceDiagram
    actor FA as Field agent
    participant UI as Streamlit
    participant GW as Gateway
    participant AI as ai-orchestrator
    participant LLM as Gemini
    participant CORE as core-service
    FA->>UI: "Ramesh, North Field, 50 kg urea, 1350, today"
    UI->>GW: POST /api/v1/chat (JWT)
    GW->>GW: verify JWT, rate limit, size limit
    GW->>AI: POST /internal/v1/chat (actor headers)
    AI->>LLM: classify intent
    AI->>LLM: extract fields
    AI->>CORE: resolve farmer and field
    AI-->>GW: summary, awaiting Yes or No
    GW-->>UI: summary
    FA->>UI: Yes
    UI->>GW: POST /api/v1/chat/confirm
    GW->>AI: resume graph
    AI->>CORE: save expense (source CHAT)
    CORE->>CORE: validate, insert, audit log
    AI-->>UI: saved
```

Authentication sequence (Phase 1): Streamlit sends credentials to the gateway; the gateway asks core-service to verify them; core-service returns the identity (id, role); the gateway signs a JWT with an expiry and returns it.

## 6. Cross-cutting design

**Connections.** SQLAlchemy `NullPool`, so each connection is closed when its unit of work ends. Sessions open only through `async with`. A per-service semaphore caps concurrent connections; waiting past a short timeout raises `CapacityError`. Connect, statement, lock and idle-in-transaction timeouts come from settings.

**Exceptions.** A base `AppError` with subclasses (validation, authentication, permission, not found, conflict, rate limit, database, LLM, upstream service, capacity). Routes, services and repositories only raise. One handler per service maps them to an HTTP status and the body `{"error": {"code", "message", "request_id"}}`. Causes are kept with `raise ... from`; internal details never reach the response. The gateway client re-raises core-service errors as the same class using the error `code`.

**Logging.** `logging.getLogger(__name__)` in every module, configured once per service from settings. A request id is created at the gateway (or accepted from a valid header), stored in a context variable, added to every log line and sent on every internal call. Secrets, database URLs, tokens and personal data are never logged. Ruff rule `T20` rejects `print`.

**Denial-of-service limits (gateway, all in settings).** Per-client rate limit; request body size limit; input length limits in schemas; request timeout; page size cap; cap on concurrent LLM calls (Phase 3).

**Security.** Passwords and PINs hashed with scrypt (standard library) and a per-user salt. Failed logins lock the account for a short time. JWT HS256 with expiry. Role check at the gateway; role and assignment check again in core-service, which owns the data.

## 7. API contracts

Public API (gateway, `/api/v1`). Internal API (core-service, `/internal/v1`) mirrors it for Phase 1.

| Method and path | Role | Purpose | Phase |
|---|---|---|---|
| POST `/api/v1/auth/login` | public | body `{username, password}` or `{phone, pin}`; returns `{access_token, expires_in, role}` | 1 |
| GET `/api/v1/auth/me` | any | current identity | 1 |
| POST `/api/v1/agents` | admin | create field agent | 1 |
| GET `/api/v1/agents` | admin | list field agents (paged) | 1 |
| POST `/api/v1/farmers` | agent | create farmer profile and PIN | 1 |
| GET `/api/v1/farmers` | agent, admin | list assigned (agent) or all (admin), paged | 1 |
| GET `/api/v1/farmers/{id}` | agent, admin, farmer (self) | farmer detail | 1 |
| PUT `/api/v1/farmers/{id}/agent` | admin | assign or reassign | 1 |
| Fields, crop cycles, expenses, void | agent | CRUD and void | 2 |
| POST `/api/v1/chat`, `/chat/confirm` | all | supervisor entry; confirm Yes or No | 3 |
| Income, balance sheet, farmer summary | agent, farmer | records and reports | 4 |
| Notifications, schemes, matches | all by role | inbox, scheme workflow | 5 |
| Reminders, farmer chat, tasks | by role | advice and tasks | 6 |

Error body for every failure: `{"error": {"code": "NOT_FOUND", "message": "...", "request_id": "..."}}`.

## 8. SRS requirement map

| Phase | Requirements | Components |
|---|---|---|
| 0 | NFR-8 (test tooling) | docs, scaffold, check scripts |
| 1 | ACC-1, ACC-2, ACC-3, ACC-4, ENT-2, NFR-5 | gateway, core-service (users, farmers), frontend login |
| 2 | ENT-3, ENT-4, ENT-5, ENT-8, ENT-9, ENT-10, ENT-11, RMD-1 | core-service, frontend forms and master data |
| 3 | ENT-1, ENT-6, ENT-7, SUP-1, SUP-2, SUP-4, SUP-5, ACC-5, NFR-2, NFR-3, NFR-4, NFR-9 | ai-orchestrator (supervisor, data entry), LLM interface |
| 4 | BAL-1 to BAL-8, NFR-1 | core-service calculators, balance sheet agent, My money page |
| 5 | NTF-1 to NTF-7, SCH-1 to SCH-8 | notifications, scheme matching agent and rules engine |
| 6 | RMD-2 to RMD-7, ADV-1 to ADV-8, EXP-1, SUP-3, NFR-6, NFR-7 | scheduler, season reminder agent, farmer chatbot |

Every SRS requirement ID appears in exactly one row.

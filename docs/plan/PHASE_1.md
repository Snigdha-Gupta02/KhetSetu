# Phase 1

**SRS requirements:** ACC-1, ACC-2, ACC-3, ACC-4, ENT-2, NFR-5

## Goal
Foundation and access: configuration, logging, error handling, database connection rules, login for the three roles, farmer profiles and assignment, and gateway protection.

## Scope
- `shared`: error classes and mapping, request id, logging setup, role and contract models
- core-service: settings, `NullPool` database manager with semaphore and timeouts, ORM models and Alembic migration for `users` and `farmers`, repositories, scrypt hasher, login with lockout, agent creation, farmer create, list, get and assign
- gateway: JWT, rate limit, body size and request timeout, core client, login, agents and farmers routes
- frontend: Streamlit login page, session manager, API client
- Admin seed script

## Out of scope
- Fields, expenses and any other data entry (Phase 2)
- Any AI code (Phase 3)
- Notifications (Phase 5)
- Farmer and agent screens beyond login

## Features and branches

| Branch | Feature |
|---|---|
| `feature/p1-shared-core-db` | shared package, core settings, database manager, models, migration, repositories |
| `feature/p1-auth` | hasher, lockout, login, agent management, admin seed |
| `feature/p1-farmers` | farmer create, list, get, assign with access checks |
| `feature/p1-gateway` | gateway security, limits, routes, core client |
| `feature/p1-frontend` | Streamlit login page |

## Files to create or change
- shared/khetsetu_shared/**
- services/core-service/app/**, migrations/**, tests/**
- services/gateway/app/**, tests/**
- frontend/app/**, tests/**
- scripts/seed_admin.py

## Tests
- Hasher, token codec, rate limiter, lockout (unit)
- Services with fake repositories (success and failure)
- Repositories against `TEST_DATABASE_URL`
- No connection remains open after success, error, timeout and concurrent load
- API tests for login, role and assignment checks, error body shape
- Frontend client and session tests with a mocked transport

## Dependencies
- Phase 0

## Acceptance criteria
- Admin logs in, creates an agent; agent creates a farmer; farmer logs in with phone and PIN
- An agent cannot read another agent's farmer; a farmer reads only self
- Wrong password five times locks the account briefly
- Every response error has the standard body and request id
- Unknown routes, oversized bodies and bursts are rejected

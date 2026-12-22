# Phase 0

**SRS requirements:** NFR-8 (test tooling)

## Goal
Documentation, repository setup and the project scaffold, so every later phase starts on the same rules.

## Scope
- Architecture and tech stack documents
- Phase plan files
- Tooling: ruff config, pytest config, `scripts/check_limits.py`, `scripts/run_checks.py`
- Python packaging for `shared` and each service

## Out of scope
- Any runtime code

## Features and branches

| Branch | Feature |
|---|---|
| `feature/p0-docs` | ARCHITECTURE.md, TECH_STACK.md, phase files |
| `feature/p0-scaffold` | pyproject files, ruff and pytest config, check scripts, size-limit tests |

## Files to create or change
- docs/architecture/ARCHITECTURE.md
- docs/TECH_STACK.md
- docs/plan/PHASE_*.md
- pyproject.toml
- scripts/check_limits.py
- scripts/run_checks.py
- tests for check_limits

## Tests
- `check_limits` flags a long function, class and file and passes a clean one

## Dependencies
- None

## Acceptance criteria
- `python scripts/run_checks.py` runs ruff, size check and pytest
- All SRS IDs are mapped to one phase

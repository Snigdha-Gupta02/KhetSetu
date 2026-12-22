# Phase 6

**SRS requirements:** RMD-2 to RMD-7, ADV-1 to ADV-8, EXP-1, SUP-3, NFR-6, NFR-7

## Goal
Scheduler, season reminders, farmer chatbot, expiry reminders and performance checks.

## Scope
- Daily job calling agents directly
- Season reminder agent with plan, one per field per season
- Farmer chatbot with context, language, safety wording, ask-my-agent task, history, off-topic refusal, knowledge documents (Could)
- Expiry reminder (Could), second reminder (Could)
- Idempotent re-runs and timing checks

## Out of scope
- Anything listed under Out of scope in the SRS

## Features and branches

| Branch | Feature |
|---|---|
| `feature/p6-scheduler` | job runner and idempotency |
| `feature/p6-season-reminders` | plan builder and notification |
| `feature/p6-farmer-chatbot` | chatbot and tasks |
| `feature/p6-extras` | expiry and second reminder |

## Files to create or change
- orchestrator scheduler and agents
- core reminder queries
- frontend Ask and Inbox pages

## Tests
- Re-run sends no duplicates; Hindi and English output; chatbot cannot write; reply and report timing

## Dependencies
- Phase 4
- Phase 5

## Acceptance criteria
- Field starting in 30 days gets one reminder in the farmer's language
- Farmer asks in Hindi and gets Hindi
- Ask my field agent creates a task

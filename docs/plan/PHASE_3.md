# Phase 3

**SRS requirements:** ENT-1, ENT-6, ENT-7, SUP-1, SUP-2, SUP-4, SUP-5, ACC-5, NFR-2, NFR-3, NFR-4, NFR-9

## Goal
The LLM interface, supervisor and data entry agent with the Yes or No step.

## Scope
- ai-orchestrator service with its own schema `ai`
- `LlmClient` interface and Gemini implementation, concurrent-call cap in the gateway
- Supervisor with role routing and refusal; data entry agent with Pydantic extraction, one retry, one question, summary, interrupt, save through core-service tools
- Agent logs and audit log with source CHAT or FORM
- Prompt and template files in English and Hindi

## Out of scope
- Balance sheet, schemes, reminders, chatbot agents

## Features and branches

| Branch | Feature |
|---|---|
| `feature/p3-llm-interface` | LLM interface, Gemini client, settings |
| `feature/p3-supervisor` | supervisor graph and role routing |
| `feature/p3-data-entry-agent` | extraction, summary, confirm, save |
| `feature/p3-chat-ui` | Chat entry page |

## Files to create or change
- services/ai-orchestrator/**
- gateway chat routes
- frontend Chat entry page

## Tests
- Gemini mocked: success, invalid output, provider failure; No saves nothing; role routing table; logs written

## Dependencies
- Phase 2

## Acceptance criteria
- Message becomes a summary; Yes saves, No does not
- Missing detail produces one question
- Farmer cannot reach the data entry agent
- Provider failure saves nothing

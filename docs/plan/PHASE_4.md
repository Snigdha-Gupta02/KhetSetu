# Phase 4

**SRS requirements:** BAL-1 to BAL-8, NFR-1

## Goal
Income records and all profit calculations by code.

## Scope
- Incomes, calculators for expense, income, profit by crop, field, season and overall, general-cost split setting
- Balance sheet agent for chat questions that use the calculation tool
- Balance sheet page and farmer My money page with green and red
- Export CSV or PDF only if time allows (Could)

## Out of scope
- Scheme and reminder features

## Features and branches

| Branch | Feature |
|---|---|
| `feature/p4-income` | income records |
| `feature/p4-calculators` | profit calculators and reports |
| `feature/p4-balance-agent` | chat answers from the calculator |
| `feature/p4-balance-ui` | agent and farmer pages |

## Files to create or change
- core calculators and routes
- orchestrator balance agent
- frontend pages

## Tests
- Calculator unit tests with exact decimals, voided rows ignored, chat answer equals report

## Dependencies
- Phase 3

## Acceptance criteria
- Report shows best and worst crop
- Chat answer matches the report
- Farmer sees cost, income and profit per crop

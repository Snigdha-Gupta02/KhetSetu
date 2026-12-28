# Phase 2

**SRS requirements:** ENT-3, ENT-4, ENT-5, ENT-8, ENT-9, ENT-10, ENT-11, RMD-1

## Goal
Plain-code data entry by form for fields, crop cycles and expenses, plus master data and voiding.

## Scope
- core-service: fields, crops, season calendar, crop cycles, expenses, voiding with reason, warnings (area over total land, duplicate expense)
- Gateway routes and Streamlit forms and master data pages

## Out of scope
- Chat entry and AI (Phase 3)
- Income (Phase 4)

## Features and branches

| Branch | Feature |
|---|---|
| `feature/p2-fields-cycles` | fields and crop cycles |
| `feature/p2-expenses` | expense lines, validation, duplicate warning, void |
| `feature/p2-master-data` | crop list and season calendar for admin |

## Files to create or change
- core models, migration, repositories, services, routers
- gateway routes
- frontend Forms, My farmers and Master data pages

## Tests
- Amount above zero, exact echo of values, void excludes entry, warnings need confirmation

## Dependencies
- Phase 1

## Acceptance criteria
- Agent records a field, a cycle and an expense by form
- Voided expense disappears from lists
- Warnings shown and save only after confirmation

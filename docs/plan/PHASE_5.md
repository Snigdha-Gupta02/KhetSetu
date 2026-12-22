# Phase 5

**SRS requirements:** NTF-1 to NTF-7, SCH-1 to SCH-8

## Goal
Notification inbox and channels, then the scheme workflow.

## Scope
- Notification storage, unique event key, inbox with unread count, console channel behind a channel interface
- Scheme upload as text or PDF, AI proposed rules, human approval, rules engine in code, matches, alerts, agent tasks for missing details
- Mark applied or not interested (Could)

## Out of scope
- Season reminders and chatbot

## Features and branches

| Branch | Feature |
|---|---|
| `feature/p5-notifications` | storage, channels, inbox |
| `feature/p5-scheme-rules` | scheme model, proposal agent, approval |
| `feature/p5-scheme-matching` | eligibility engine, alerts, MAYBE tasks |

## Files to create or change
- core notifications and schemes
- orchestrator scheme agent
- frontend Inbox and Schemes pages

## Tests
- Eligibility ELIGIBLE, MAYBE, NOT_ELIGIBLE with reasons; deadline passed; notified once; unique event key

## Dependencies
- Phase 3

## Acceptance criteria
- Approved scheme alerts eligible farmers once
- MAYBE farmer causes a task for the agent
- Opening a notification marks it read

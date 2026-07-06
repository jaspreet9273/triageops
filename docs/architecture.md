# Architecture

## Overview

TriageOps is a multi-agent pipeline that ingests a support ticket, classifies
it, drafts a response, and decides whether a human needs to review it before
it goes out. It is intentionally built without a heavyweight agent framework
(no LangGraph, no CrewAI) — the orchestration is a small, explicit state
machine in plain Python, because the flow itself is simple enough that a
framework would add indirection without adding capability.

## Components

```
                    ┌─────────────┐
   POST /tickets ──▶│   FastAPI   │
                    └──────┬──────┘
                           │
                           ▼
                 ┌───────────────────┐
                 │    orchestrator    │  (state machine)
                 └─────────┬─────────┘
                           │
              ┌────────────┴────────────┐
              ▼                         │
      ┌───────────────┐                 │
      │  triage_agent  │                 │
      └───────┬───────┘                 │
              │                          │
     escalated? ──yes──▶ ESCALATED ──────┘
              │no
              ▼
    ┌─────────────────────┐
    │  specialist_agent     │
    │  (technical/billing/  │
    │   account/general)    │
    └──────────┬───────────┘
               │
    needs_escalation? ──yes──▶ ESCALATED
               │no
               ▼
            RESOLVED
```

Both agents call the same `OllamaClient`, wrapped in a hand-rolled circuit
breaker (`app/services/circuit_breaker.py`) and retried on malformed JSON
output via `tenacity`.

## Data model

- `Ticket` — the incoming support request and its current pipeline status
  (`received` → `triaged` → `in_specialist_review` → `resolved` / `escalated`)
- `TriageDecision` — one row per ticket, the triage agent's classification,
  reasoning, and escalation call
- `SpecialistDecision` — one row per ticket (only created if triage didn't
  already escalate), the specialist's drafted response and its own
  escalation call

Every decision is persisted, not just the final outcome, so the full
reasoning trail for a ticket can be reconstructed after the fact — this is
the audit trail a real support team would need to trust an automated system.

## Why a hand-rolled state machine instead of a framework

The pipeline has exactly two branch points (does triage escalate, does the
specialist escalate) and no loops, retries-with-different-agents, or
dynamic routing between more than two agents. A framework like LangGraph
earns its complexity on graphs with many nodes, conditional edges, and
shared mutable state across many steps. Here it would mean learning and
debugging someone else's abstraction to express `if escalated: return`.
The explicit version in `app/services/orchestrator.py` is about 40 lines,
fully typed, and every branch is directly testable without mocking a graph
runtime.

## Why Postgres enums instead of a `status` string column

`TicketStatus`, `TicketCategory`, and `TicketPriority` are native Postgres
enum types, not free-text columns with an application-level check. This
means an invalid status can never be written to the database, even by a
bug in application code or a stray manual `UPDATE`. The tradeoff — enum
migrations are more annoying than adding a string value — was worth it for
data that a support team's dashboards and reports would depend on.

## LLM boundary

Every LLM call goes through `app/services/llm_client.py`, which is the only
place in the codebase that knows about Ollama's HTTP API. If the backing
model changes (a different local model, or a hosted API), only this file
and the `OLLAMA_*` / `LLM_*` settings need to change — the agents themselves
depend only on `generate_structured(prompt, schema) -> SchemaT`.

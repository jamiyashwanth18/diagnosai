<!-- sdlc:auto:start adr -->
# ADR-0002: Use FastAPI 0.115 for Backend

Status: Accepted  
Date: 2026-12-09

## Context and Problem Statement

Which Backend technology does the project use? Decided in architecture v1.

## Considered Options

- FastAPI 0.115
- Flask
- Django

## Decision Outcome

Chosen option: FastAPI 0.115, because Approved stack. Keeps the ML inference artifact, the ASAS/SPARTAN rules engine, the condition pack and the LLM calls in one Python language with the model that produced them. Async handlers help run several Claude calls per patient inside the under-60-second window.

## Consequences

Needs an explicit background worker (RQ on Redis) for the multi-step pipeline so long runs do not block request handlers.
<!-- sdlc:auto:end adr -->
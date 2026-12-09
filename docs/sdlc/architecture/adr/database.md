<!-- sdlc:auto:start adr -->
# ADR-0003: Use PostgreSQL 16 for Database

Status: Accepted  
Date: 2026-12-09

## Context and Problem Statement

Which Database technology does the project use? Decided in architecture v1.

## Considered Options

- PostgreSQL 16
- MongoDB
- MySQL

## Decision Outcome

Chosen option: PostgreSQL 16, because Approved stack. Stores FHIR R4 bundles as JSONB to keep their native shape while relational tables carry the timeline order, 100%-traceable evidence-to-source links and clinician decisions. One database covers both the document and structured sides and keeps the small cohort fast to sort by risk and drill into.

## Consequences

JSONB flexibility shifts some validation into the app (fhir.resources handles FHIR R4 validity); fine at PoC cohort scale.
<!-- sdlc:auto:end adr -->
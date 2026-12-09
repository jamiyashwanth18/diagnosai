<!-- sdlc:auto:start adr -->
# ADR-0001: Use React 19 for Frontend

Status: Accepted  
Date: 2026-12-09

## Context and Problem Statement

Which Frontend technology does the project use? Decided in architecture v1.

## Considered Options

- React 19
- Vue
- Svelte

## Decision Outcome

Chosen option: React 19, because Approved stack. Builds both the mobile-responsive patient app and the data-dense clinician app from one codebase and shared component library, so the merged timeline and evidence pieces render identically on each side. Served as a Vite static SPA reading VITE_API_BASE_URL.

## Consequences

Two SPAs on separate origins mean auth must be an opaque Bearer token the SPA stores and sends, not cookies; acceptable and the intended design here.
<!-- sdlc:auto:end adr -->
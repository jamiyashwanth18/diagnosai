<!-- sdlc:auto:start adr -->
# ADR-0004: Use AWS for Cloud

Status: Accepted  
Date: 2026-12-09

## Context and Problem Statement

Which Cloud technology does the project use? Decided in architecture v1.

## Considered Options

- AWS
- Google Cloud
- Azure

## Decision Outcome

Chosen option: AWS, because Approved stack. Hosts the SPAs, FastAPI engine and PostgreSQL, with S3 as the natural home for supplied FHIR/claims files and the static ML artifact. Staying US-region matches the US-only posture and keeps SOC 2/HITRUST open later without re-platforming.

## Consequences

PoC runs a single instance per tier; no production-scale load testing (accepted risk NFR-019).
<!-- sdlc:auto:end adr -->
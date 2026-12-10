# Deployment Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start how-it-deploys -->
Pushes to `main` run `.github/workflows/deploy.yml`, which builds the API image (if there is a backend) and deploys the SPA to AWS Amplify. Commits touching only `docs/sdlc/**` don't deploy. Deployments can also be started from the platform's Deployment tab.
<!-- sdlc:auto:end how-it-deploys -->

<!-- sdlc:auto:start environments -->
| Name | Service | Runtime | Scaling | Environment |
|---|---|---|---|---|
| Patient SPA | React 19 static SPA (S3 static hosting) | Static assets, reads VITE_API_BASE_URL | Single demo instance | dev |
| Clinician SPA | React 19 static SPA (S3 static hosting) | Static assets, reads VITE_API_BASE_URL | Single demo instance | dev |
| API Service | FastAPI 0.115 (Uvicorn container on ECS/EC2) | Python 3.12 | Single container (PoC scale) | dev |
| Pipeline Worker | RQ worker container (same FastAPI codebase) | Python 3.12 | 1-2 workers for the 60s pipeline | dev |
| PostgreSQL | PostgreSQL 16 (RDS or container, US region) | PostgreSQL 16 | Single instance | dev |
| Redis | Redis 7 cache + queue (redis:7-alpine container) | Redis 7 | Single instance | dev |
| Amazon S3 | S3 bucket for FHIR/claims files, ML artifact, exports | Managed, US region | Managed | dev |
<!-- sdlc:auto:end environments -->

<!-- sdlc:auto:start live -->
**Frontend URL:** https://p2b51d588dc24.d3j61xaup4zgrx.amplifyapp.com

**Backend URL:** https://35-167-193-54.sslip.io/apps/2b51d588dc24/

**Database:** PostgreSQL · app

**Version:** b23746953f59

**Commit:** `b237469`

**Finished:** 2026-12-10
<!-- sdlc:auto:end live -->

<!-- sdlc:auto:start topology -->
```mermaid
graph LR
  n_Patient_SPA["Patient SPA<br/>React 19 static SPA (S3 static hosting)"]
  n_Clinician_SPA["Clinician SPA<br/>React 19 static SPA (S3 static hosting)"]
  n_API_Service["API Service<br/>FastAPI 0.115 (Uvicorn container on ECS/EC2)"]
  n_Pipeline_Worker["Pipeline Worker<br/>RQ worker container (same FastAPI codebase)"]
  n_PostgreSQL["PostgreSQL<br/>PostgreSQL 16 (RDS or container, US region)"]
  n_Redis["Redis<br/>Redis 7 cache + queue (redis:7-alpine container)"]
  n_Amazon_S3["Amazon S3<br/>S3 bucket for FHIR/claims files, ML artifact, exports"]
  n_Patient_SPA -->|"HTTPS (Bearer/invite token)"| n_API_Service
  n_Clinician_SPA -->|"HTTPS (Bearer token)"| n_API_Service
  n_API_Service -->|"TLS (psycopg)"| n_PostgreSQL
  n_API_Service -->|"TLS (enqueue + cache)"| n_Redis
  n_API_Service -->|"HTTPS (boto3)"| n_Amazon_S3
  n_Pipeline_Worker -->|"TLS (consume queue + cache)"| n_Redis
  n_Pipeline_Worker -->|"TLS (psycopg)"| n_PostgreSQL
  n_Pipeline_Worker -->|"HTTPS (load model artifact)"| n_Amazon_S3
```
<!-- sdlc:auto:end topology -->

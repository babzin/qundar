# Qundar Repository Audit

**Audit date:** 14 December 2026  
**Repository:** https://github.com/babzin/qundar  
**Reviewed ref:** `main` at `f7fd511168b71998c5f6cc676ef1b815d3c56b85`  
**Status:** Concept/scaffold only; not a runnable MVP.

## Executive summary

Qundar is described as a digital claim-verification product concept. The repository currently contains a directory structure and dependency declarations, but almost no application implementation. It must not be represented as a completed, deployed, or production-ready product.

## Repository evidence

A recursive Git tree inspection found:

- 90 tracked files in total.
- 86 tracked files are zero bytes.
- 4 tracked files contain any bytes:
  - `.gitignore` (94 bytes)
  - `README.md` (2,276 bytes)
  - `backend/requirements.txt` (539 bytes)
  - `frontend/app/page.tsx` (1 byte; effectively an empty entry point)

Important zero-byte files include:

- Backend entry point: `backend/app/main.py`
- Verification endpoint: `backend/app/api/v1/verify.py`
- Core verification logic: `backend/app/services/logic_engine.py`
- Data models: `backend/app/models/db_models.py`
- Authentication/security modules: `backend/app/core/security.py`, `backend/app/api/v1/auth.py`
- Backend test files under `backend/tests/`
- Frontend package manifest: `frontend/package.json`
- Frontend layout, pages, components, API client and Supabase client
- Browser extension manifest and popup/background files
- Docker and deployment configuration files

The dependency list declares FastAPI, SQLAlchemy, Supabase, Celery, Redis, HTTP clients, scraping libraries and monitoring packages. These declarations do not establish that the packages are installed, configured, compatible, or used by working code.

## Findings

### Critical: no runnable application

The backend entry point, frontend package manifest and main UI entry point are empty. The repository cannot currently be installed, built, started or meaningfully exercised as an application from the committed files.

### Critical: verification workflow is not implemented

There is no executable verification pipeline, source discovery, evidence extraction, claim comparison, verdict generation or provenance handling in the current tracked source.

### Critical: authentication and data protection are unimplemented

Authentication, session handling, authorization, persistence and access-control modules are empty. There is no basis to claim user accounts or protected user data are functioning.

### High: browser extension is only a placeholder

The extension manifest and its popup/background implementation are empty. The extension cannot be installed or used as a working browser extension in its current state.

### High: tests are placeholders

The tracked backend test files are zero bytes. No application tests can be run against the current implementation.

### High: deployment is not configured

The deployment guide, Dockerfiles and Compose files are empty. No reproducible deployment process is present.

### Security and privacy risks to address before real user data

These are design risks to address during implementation, not confirmed vulnerabilities in a running service:

- Validate and constrain submitted URLs and defend server-side fetches against SSRF, redirects to private networks and unsafe schemes.
- Treat scraped pages, documents and model outputs as untrusted input.
- Keep API keys and service credentials out of source control; use managed secrets in deployment.
- Enforce server-side authentication, authorization and per-user data ownership.
- Add abuse controls, rate limits, request size limits, timeouts and resource budgets.
- Define data retention, deletion, logging and privacy practices for submitted claims and browsing activity.
- Preserve source URLs, timestamps, excerpts and provenance; distinguish evidence from model-generated interpretation.
- Avoid presenting a confidence score or verdict as proof of truth. Make uncertainty and source limitations visible.

## Validation performed

- Inspected repository metadata and the recursive `main` tree.
- Confirmed the cleanup PR #1 is merged.
- Inspected the README and backend dependency declarations.
- Confirmed that key application, test, extension and deployment files are empty.

## Validation not possible

- No install, build, lint, type-check or automated test run was possible from the committed source because the package manifest and application entry points are empty.
- No live endpoint, authentication flow, database, browser extension or deployment could be tested.
- No claim is made that the product works.

## Recommended implementation sequence

1. Confirm the intended first MVP scope and supported claim/source types.
2. Establish a minimal backend and frontend that install, start and have a repeatable local development workflow.
3. Implement a narrow verification pipeline with explicit evidence provenance and uncertainty handling.
4. Add persistence and authentication only with server-side ownership checks and a clear privacy model.
5. Add URL-fetch protections, input validation, timeouts, rate limits and secret management before exposing public endpoints.
6. Build the user interface around the verified response contract.
7. Add meaningful unit, integration and end-to-end tests, including abuse and failure cases.
8. Implement the browser extension only after the web verification flow and API contract are stable.
9. Add deployment configuration, CI checks, monitoring and operational documentation.
10. Re-audit the actual implementation before describing it as a functioning MVP.

## Portfolio wording

Use wording such as:

> Qundar is an early-stage claim-verification product concept exploring multi-source evidence discovery, source provenance and a browser-based verification workflow. The repository currently contains an architectural scaffold; the core application, verification pipeline and browser extension remain to be implemented.

Do not describe Qundar as deployed, production-ready, actively verifying claims, or serving users.

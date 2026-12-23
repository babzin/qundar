# Qundar MVP handoff

**Working branch:** `feat/production-mvp-hardening`  
**Current state:** Phases 1–8 complete. Phase 9 remains.  
**Merge/deployment:** Not merged to `main`; not deployed.

## Product definition

Qundar is an evidence-led information verification and explanation product. Users can either search a question/claim or paste a public URL from a website or social platform. Both inputs enter one investigation pipeline. Qundar identifies checkable claims, retrieves accessible context, searches for supporting and contradicting evidence, assesses sources and explains what can and cannot be established.

The initial product deliberately has no mandatory accounts, social features, elaborate dashboard, browser extension or unnecessary AI modes.

## Completed phases

1. **Repository audit and architecture:** established a modular-monolith architecture and identified the incomplete frontend, browser extension and backend scaffolding.
2. **Backend foundation:** FastAPI configuration, schemas, validation, error handling, health endpoints, provider adapters and non-root container.
3. **Input and claim extraction:** search questions, direct claims, pasted text and pasted URLs; claim extraction from accessible submitted content.
4. **Research and source retrieval:** bounded search, safe public URL retrieval, DNS/IP and redirect checks, robots handling, extraction metadata and inaccessible-content states.
5. **Evidence intelligence:** source assessment, supporting/contradicting/context stances, exact quotation validation, duplicate detection and provenance metadata.
6. **Verification and reasoning:** unified investigation endpoint, question answers, nuanced verdicts, citation validation, deterministic guardrails and explicit uncertainty.
7. **Frontend and UX:** one-screen search/link experience, text fallback, source trail, verdicts, loading/error/partial states and responsive layout.
8. **Integration, security and QA:** request-size controls, rate limiting, concurrency caps, dependency audits, API/security tests, browser E2E tests and both Docker builds.

## Phase 8 acceptance evidence

GitHub Actions run [#231](https://github.com/babzin/qundar/actions/runs/51464214852) passed:
- 109 backend tests and 9 subtests.
- Python dependency audit and npm dependency audit.
- Frontend type-check and production build.
- Six Playwright browser E2E tests.
- Backend and frontend Docker builds.

## Implemented investigation flow

`POST /api/v1/investigations/run` supports:
- Search question → assessed evidence → cited plain-language answer.
- Search claim → claim research → verdict and source trail.
- Pasted URL → safe retrieval → claim extraction → research and verdict.
- Pasted text → claim extraction → research and verdict.

The system is bounded to three claims, five research sources per claim, fifteen total research sources and a 180-second investigation deadline.

## Security controls

- Public-only URL retrieval, redirect revalidation, strict timeouts and response limits.
- Request body maximum 600 KB.
- Per-client-peer rate limit: 10 requests/minute across expensive API routes, plus 5 investigations/minute.
- Three concurrent expensive requests.
- Request IDs, no-store API responses, validation errors that do not echo submitted values and baseline security headers.
- Exact-origin CORS; no wildcard or credentialed CORS.
- Frontend Content Security Policy and browser security headers.
- Python and npm dependency audits in CI.

The limiter and semaphore are process-local and reset on restart. The backend Dockerfile explicitly runs one Uvicorn worker. Do not scale to multiple workers/replicas until a shared limiter or trusted edge rate limiting is added. See [SECURITY.md](SECURITY.md).

## Known limitations and blockers

- No live Serper or Anthropic requests have been made with production credentials.
- The configured Anthropic model must be confirmed against the owner's provider account before launch.
- No labelled real-world verdict evaluation or calibration has been completed.
- Source independence remains explicitly unestablished.
- No authentication, persistence, user history or database.
- No external penetration test or independent security review.
- No deployment or production monitoring.
- The repository has no usable original Qundar logo, confirmed slogan or colour tokens. No replacement branding was invented; the frontend uses system colours and plain product-name text. The existing logo/favicon placeholders remain untouched.

## Phase 9 — remaining work

- Finish repository cleanup without deleting owner branding or working modules.
- Finalise environment configuration and remove stale provider defaults.
- Add Docker Compose and production deployment/runbook documentation.
- Add liveness/readiness checks and verify container startup/shutdown behaviour.
- Validate production CORS, HTTPS, proxy trust, single-worker rate-limit assumptions and secret handling.
- Run final acceptance checks and a credentialed provider smoke test if the owner supplies valid provider credentials.
- Do not claim production readiness until these checks pass.

## Operating constraints

- Keep all work on the feature branch until the owner reviews it.
- Do not merge to `main`, deploy publicly, spend money or enable paid provider usage without explicit authorisation.
- Never claim a live provider test, deployment or security review that was not performed.
- Preserve the Qundar name, slogan, logo and colours exactly; do not invent substitutes.

# Qundar MVP handoff

**Product:** Qundar  
**Repository:** https://github.com/babzin/qundar  
**Current development branch:** feat/production-mvp-hardening  
**Phase status:** Phase 1 architecture and repository audit documented; Phase 2 is next.

## Product definition

Qundar is an evidence-led claim-verification and information-explanation product. Users must be able to:

1. Search by entering a question or factual claim.
2. Paste a URL from a website, article, blog or public social-media post.

Both entry paths feed one investigation pipeline. Qundar should retrieve accessible context, extract distinct checkable claims, research supporting and contradicting evidence, assess source provenance and independence, and explain what the available evidence establishes and what remains uncertain.

A public URL is not guaranteed to be machine-accessible. Private, deleted, login-gated, blocked or unsupported content must be reported as inaccessible; the product must never pretend it inspected content it could not retrieve. A pasted-text fallback should be available. Image and transcript input should only be exposed after implementation and testing.

## Current implementation

The repository contains an initial Python 3.12 + FastAPI backend foundation:

- Environment-backed settings and explicit CORS origin validation.
- Root, liveness and versioned API health endpoints.
- POST /api/v1/verify with request validation.
- Serper search-result snippet discovery with bounded requests and URL filtering.
- Anthropic structured assessment with bounded timeouts and retries.
- Checks that model-referenced URLs match URLs returned by search.
- Conservative verdict safeguards and explicit insufficient-evidence responses.
- Non-root backend Docker image.
- GitHub Actions workflow for backend unit tests and container build.
- Unit tests for configuration, health, provider clients, verification logic and endpoint behaviour.

Pull request #3, which introduced this backend foundation, is merged into main. Its recorded GitHub Actions run #58 passed 19 backend tests and built the Docker image. Provider tests used deterministic mocks; live Serper and Anthropic requests were not verified with real credentials. This historical result is not a fresh test run.

## Not implemented

- Functional frontend; current frontend files are empty placeholders.
- URL submission and safe full-source retrieval.
- Social-platform content adapters.
- Atomic claim extraction from articles/posts.
- Full-text evidence extraction and source-passage attribution.
- Content fingerprinting, duplicate clustering and syndication analysis.
- Strong source-independence assessment beyond the current hostname heuristic.
- Unified investigation orchestrator and complete structured report.
- Rate limiting, abuse controls and provider-cost budgets.
- Persistence, accounts and verification history.
- End-to-end tests, live provider smoke tests, load tests, monitoring and deployment.
- Browser extension.

The current verification endpoint assesses search snippets, not full article content. Distinct hostnames do not prove independent ownership or reporting. The endpoint has no authentication or rate limiting and must not be exposed publicly yet.

## Brand preservation

The product name remains Qundar. The user explicitly requires the existing slogan, logo and colour palette to remain unchanged. Do not redesign, replace, approximate or invent these assets/tokens, and do not import another project's branding. The current tracked repository does not contain a usable Qundar logo asset, confirmed slogan or non-empty frontend colour tokens; these are zero-byte placeholders or absent. Preserve the existing owner-approved identity wherever its source is available. Do not substitute an unapproved headline for the slogan.

## Target architecture

See docs/PRODUCT_ARCHITECTURE.md for the complete product definition, UX, investigation lifecycle, service boundaries, conceptual API/report contract, URL-fetch security requirements, evidence-integrity rules and nine-phase acceptance plan.

The intended implementation is a small modular monolith:
- Frontend: Next.js App Router + TypeScript.
- Backend: Python 3.12 + FastAPI + Pydantic.
- One investigation orchestrator for search and URL input.
- Replaceable search and language-model provider adapters.
- Dedicated safe retrieval, claim extraction, source normalisation, deduplication, evidence assessment, reasoning and reporting components.

Preserve and improve working backend code rather than rewriting it for novelty. Avoid premature microservices, Redis, Celery, mandatory accounts and unnecessary features.

## Security and privacy boundaries

- Do not fetch arbitrary URLs until SSRF-resistant retrieval is implemented and tested, including DNS/IP validation, redirect revalidation, timeouts, port restrictions, response-size and content-type limits.
- Treat user input, retrieved pages and model output as untrusted.
- Do not bypass platform login restrictions, private-account controls, paywalls or access restrictions.
- Respect platform terms, privacy and copyright.
- Validate source attribution and never invent citations, dates or quotations.
- Do not infer source independence from hostname alone.
- Do not treat lack of evidence as proof that a claim is false.
- Define retention and deletion before adding persistent history.
- Add request limits, concurrency controls and provider-cost budgets before public exposure.
- Keep secrets out of source control and logs.
- Do not spend money, enable paid provider usage or deploy without explicit authorisation.

## Phase gates

1. Repository audit and architecture — documented.
2. Core backend foundation.
3. Input and claim extraction.
4. Research and source retrieval.
5. Evidence intelligence.
6. Verification and reasoning.
7. Frontend and UX.
8. Integration, security and QA.
9. Deployment and production readiness.

A phase is complete only when its changes are committed to the working branch and its acceptance checks are evidenced. Do not describe Qundar as production-ready until phase 9 acceptance has passed.

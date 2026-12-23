# Qundar MVP handoff

**Product:** Qundar  
**Repository:** https://github.com/babzin/qundar  
**Current development branch:** feat/production-mvp-hardening  
**Phase status:** Phases 1 and 2 complete. Phase 3 is next.

## Product definition

Qundar is an evidence-led claim-verification and information-explanation product. Users must be able to:

1. Search by entering a question or factual claim.
2. Paste a URL from a website, article, blog or public social-media post.

Both entry paths feed one investigation pipeline. Qundar should retrieve accessible context, extract distinct checkable claims, research supporting and contradicting evidence, assess source provenance and independence, and explain what the available evidence establishes and what remains uncertain.

A public URL is not guaranteed to be machine-accessible. Private, deleted, login-gated, blocked or unsupported content must be reported as inaccessible; the product must never pretend it inspected content it could not retrieve. A pasted-text fallback should be available. Image and transcript input should only be exposed after implementation and testing.

## Completed phase 1 — audit and architecture

- Audited the full tracked repository tree: 100 file entries, 76 zero-byte files, 23 substantive files and one effectively empty one-byte frontend entry point.
- Inspected all substantive backend source, tests, project documentation, CI and repository history.
- Recorded that PR #3 is merged and that its 19-test/Docker result is historical CI evidence, not a fresh test run.
- Documented the product definition, dual input paths, investigation lifecycle, verdict semantics, evidence integrity rules, service boundaries, conceptual contracts and security requirements.
- Locked the existing Qundar name, slogan, logo and colours against modification. No replacement branding was created.
- Added docs/PRODUCT_ARCHITECTURE.md and refreshed docs/REPOSITORY_AUDIT.md, README.md and this handoff.

## Completed phase 2 — core backend foundation

- Added a standard API error response contract.
- Added safe, consistent validation and HTTP error envelopes. Validation responses do not echo submitted values.
- Added server-generated request IDs and response headers to support request tracing.
- Added baseline browser security headers, with HSTS enabled only in production mode.
- Added bounded, validated configuration for input size, claims, sources, source bytes, redirects, provider/request timeouts and concurrency planning.
- Wired configured provider timeouts and per-claim source limits into the existing verification service.
- Introduced provider Protocol interfaces so the verification service is not tied to concrete vendor classes.
- Preserved the existing verification endpoint and its conservative snippet-based behaviour.
- Added tests for safe error envelopes, request IDs, security headers and resource-setting bounds.

### Phase 2 verification

GitHub Actions run #72 passed on commit d578429791e2ff78bddbe3086523bb7540d6e0a1:

- Backend tests: 24 passed.
- Backend Docker image build: passed.

Run: https://github.com/babzin/qundar/actions/runs/51454911891

This confirms the committed backend foundation and tests build in CI. It does not prove live provider credentials, URL retrieval, frontend behaviour or production deployment.

## Existing implementation boundary

The current verification endpoint still assesses search-result snippets, not full article contents. Distinct hostnames do not prove independent ownership or reporting. The frontend, URL retrieval, social-platform adapters, atomic claim extraction, source deduplication, persistence, authentication, rate limiting, end-to-end testing, deployment and monitoring are not yet implemented.

The endpoint has no authentication or rate limiting and must not be exposed publicly. CORS is not access control.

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

## Remaining phase gates

3. Input and claim extraction.
4. Research and source retrieval.
5. Evidence intelligence.
6. Verification and reasoning.
7. Frontend and UX.
8. Integration, security and QA.
9. Deployment and production readiness.

A phase is complete only when its changes are committed to the working branch and its acceptance checks are evidenced. Do not describe Qundar as production-ready until phase 9 acceptance has passed.

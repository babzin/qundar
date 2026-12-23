# Qundar repository audit

**Audit date:** 23 December 2026  
**Repository:** https://github.com/babzin/qundar  
**Audited base:** main at 2c9c5f692e67db054774229e7ba017fe73b8b80f  
**Working branch:** feat/production-mvp-hardening  
**Phase:** 1 — repository audit and architecture  
**Status:** Backend foundation exists; complete product is not implemented.

## Executive summary

Qundar is an evidence-led claim-verification and information-explanation product. The agreed first-release experience has two equally important entry paths: users can search by entering a question/claim, or paste a URL from the web or public social media. Both paths should enter one investigation pipeline that retrieves accessible context, extracts checkable claims, searches for supporting and contradicting evidence, assesses provenance and source independence, and returns a clear explanation with traceable sources and limitations.

The repository is no longer accurately described as a scaffold-only project. It contains a working initial FastAPI backend foundation, provider adapters, verification logic, unit tests, a non-root Dockerfile and backend CI. However, it remains an incomplete product: the frontend is effectively empty, source retrieval is not implemented, verification relies on search snippets, and public-service safeguards and end-to-end product workflows are missing.

## Repository inventory

The recursive tree at the audited base contains 100 tracked file entries:

- 76 files are zero bytes.
- 23 files contain substantive content.
- 1 file, frontend/app/page.tsx, contains only one byte and is effectively empty.

The substantive files are:

- README.md
- .gitignore
- .github/workflows/backend-ci.yml
- backend/.dockerignore
- backend/.env.example
- backend/Dockerfile
- backend/app/main.py
- backend/app/api/v1/verify.py
- backend/app/core/config.py
- backend/app/models/schemas.py
- backend/app/services/llm_client.py
- backend/app/services/logic_engine.py
- backend/app/services/serper_client.py
- backend/requirements.txt
- backend/tests/test_config.py
- backend/tests/test_health.py
- backend/tests/test_llm_client.py
- backend/tests/test_logic_engine.py
- backend/tests/test_search_client.py
- backend/tests/test_verify.py
- docs/CASE_STUDY.md
- docs/MVP_HANDOFF.md
- docs/REPOSITORY_AUDIT.md

The 76 empty files include most frontend pages/components/configuration, the Chrome extension, database/auth/history/reporting scaffolds, scraper/retrieval placeholders, rate-limiter placeholders, migrations, deployment documentation and several test placeholders. Empty placeholders are not evidence that those features exist.

## Implemented backend foundation

The non-empty backend source currently provides:

- Python 3.12 + FastAPI application.
- Environment-backed settings and explicit CORS-origin validation.
- Root, liveness and versioned health endpoints.
- A POST claim-verification endpoint.
- Pydantic request and response schemas.
- Serper search-result snippet discovery with bounded results, HTTP timeouts and basic URL validation.
- Anthropic structured assessment with bounded timeouts and retries.
- Checks that model-referenced URLs exactly match URLs returned by the search provider.
- Conservative verdict safeguards, including a minimum distinct-hostname heuristic for directional verdicts and requirements for mixed evidence.
- Explicit insufficient-evidence responses and limitations.
- A non-root backend Docker image.
- A GitHub Actions workflow that runs backend unit tests and builds the backend container.

The existing backend is worth preserving and incrementally improving. It should not be rewritten merely for novelty.

## Verified history and current confidence

Pull request #3, “Build initial FastAPI backend foundation”, is merged into main. Its description records GitHub Actions run #58 as passing, with 19 backend tests and a Docker image build. Provider interactions in those tests used deterministic mocks. The documentation explicitly says live Serper and Anthropic requests were not tested with real credentials.

This audit has inspected the committed source and GitHub history. It has not independently rerun the test suite in a local checkout during this phase. The historical CI result must not be represented as a fresh test run.

## Critical product gaps

### 1. No functional frontend

The frontend package manifest, layout, stylesheet, pages, components, API client and configuration are empty. The only page entry point is a one-byte placeholder. There is no usable homepage, shared search/link input, result view, responsive UI or frontend integration.

### 2. Search-snippet-only assessment

The current flow asks the model to assess search-result snippets. Snippets can omit context or distort meaning. Full-source retrieval and source-passage extraction are required before Qundar can make stronger evidence-backed assessments.

### 3. No URL or social-content intake

There is no endpoint or workflow for a user to submit a URL and have its accessible article/post content retrieved, contextualised and checked. Public social links may be inaccessible due to platform restrictions; the product must communicate that limitation and provide a pasted-text fallback.

### 4. No atomic claim extraction

The current endpoint accepts one claim string. It does not identify multiple factual claims in an article or post, separate opinions/predictions, or investigate each checkable claim independently.

### 5. Weak source-independence heuristic

The current code treats distinct hostnames as a source-diversity signal. Different hostnames do not prove independent reporting or ownership. Qundar needs content fingerprints, canonicalisation and source relationship analysis for duplicates, syndication and shared origins.

### 6. No public abuse controls

The verification endpoint currently has no authentication or rate limiting. CORS is not access control. Before public exposure, Qundar needs request limits, abuse protection, provider-cost budgets, concurrency/timeouts and a deliberate access policy.

### 7. No persistence/privacy model

There is no database, account system, history or retention/deletion policy. Mandatory accounts are not required for a basic one-off investigation. Persistence should only be added with an explicit privacy and retention design.

### 8. No end-to-end or deployment readiness

No functional frontend, real provider smoke tests, end-to-end workflows, load tests, production monitoring or verified deployment process is present. The root and backend Compose files and deployment guide are empty.

## Security and integrity requirements

- Treat all user input, URLs, fetched content and model output as untrusted.
- Implement SSRF-resistant URL retrieval before fetching user-submitted URLs or search results: validate schemes, resolve and block non-public IPs, defend against DNS rebinding, revalidate redirects, restrict ports, timeouts, response size and content type.
- Do not bypass authentication, private-account restrictions, paywalls or platform access controls.
- Respect platform terms, robots policies, privacy and copyright constraints.
- Protect against prompt injection by treating retrieved material as data, not instructions.
- Validate that every cited source was actually retrieved or directly inspected.
- Do not invent citations, publication dates, quotations or evidence.
- Distinguish primary evidence, secondary reporting, repeated/syndicated content and model interpretation.
- Do not infer source independence from hostname alone.
- Do not treat absence of evidence as proof of falsity.
- Do not display confidence as a calibrated probability without a tested calibration method.
- Keep secrets out of source control and logs.
- Do not enable paid services, spend money or deploy without explicit authorisation.

## Brand preservation

The product name remains **Qundar**. The user explicitly requires that the existing slogan, logo and colour palette remain unchanged.

The currently inspected tracked repository does not contain a usable logo asset, a confirmed slogan or non-empty frontend colour tokens. Frontend icon/image placeholders are zero-byte files. This audit therefore locks the existing brand identity against modification; it does not invent replacements. Do not substitute the previously suggested “Know what's true. Understand why.” headline for the existing slogan, and do not import another project's colour palette. Any original brand assets/tokens located or supplied later must be used unchanged.

## Architecture decision

Use a small modular monolith, not premature microservices.

- Frontend: Next.js App Router + TypeScript, consistent with the planned repository structure.
- Backend: Python 3.12 + FastAPI + Pydantic.
- One investigation orchestrator handles both search and URL submissions.
- Provider adapters keep search and language-model vendors replaceable.
- Retrieval is a dedicated, security-critical component.
- Claim extraction, source normalisation, deduplication, evidence assessment, reasoning and reporting have explicit service boundaries.
- Keep the existing Serper and Anthropic adapters where they remain useful, but make provider use configurable and budgeted.
- Defer Redis, Celery, database, accounts and browser extension until an implemented requirement justifies them.
- Do not expose the service publicly until the appropriate request, cost and URL-fetch controls are in place.

The detailed target design, conceptual contracts, retrieval security requirements, verdict semantics and phase acceptance gates are documented in docs/PRODUCT_ARCHITECTURE.md.

## Phase 1 completion criteria

- Inspected repository tree and all substantive source/documentation files.
- Distinguished implemented backend code from empty scaffolding.
- Recorded verified historical test evidence without claiming a fresh test run.
- Defined the agreed search and pasted-link product experience.
- Defined the common investigation lifecycle and evidence integrity rules.
- Documented architecture, service boundaries, security requirements and deferred scope.
- Locked the existing name, slogan, logo and colours against modification.
- Established the working branch without changing main.

## Validation not performed in this audit

- No local test suite was rerun.
- No live Serper or Anthropic request was made.
- No frontend build or browser test was possible because the frontend is empty.
- No database, authentication, social-platform retrieval, deployment or production security test was performed.

## Next phase

Phase 2 will establish the backend contracts and modular foundation for a unified investigation workflow. It must preserve existing verified behaviour while introducing explicit request validation, orchestration boundaries, safe error handling and resource budgets. URL fetching itself must not be enabled until the SSRF protections are implemented and tested in the appropriate retrieval phase.

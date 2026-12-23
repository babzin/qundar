# Qundar

**An evidence-led information verification and explanation product.**

Qundar helps people investigate factual claims, understand what available evidence establishes, and inspect the sources behind an explanation.

## How Qundar works

Qundar has two equally important ways to start an investigation:

1. **Search:** enter a question or factual claim.
2. **Paste a link:** submit a URL to an article, website or public social-media post found online.

Both paths should enter the same investigation pipeline. Qundar should retrieve accessible context, identify individual checkable claims, search for supporting and contradicting evidence, assess source provenance and independence, and explain the findings in plain language.

Public URLs are not always accessible to automated retrieval. Private, deleted, login-gated, blocked or unsupported content must be identified honestly. Users can provide relevant text as a fallback. Qundar must never claim to have inspected content it could not access.

## Product principles

- Lead with a clear answer, then show the explanation and evidence.
- Cite sources that were actually retrieved or inspected.
- Distinguish primary evidence, secondary reporting, repeated/syndicated content and model interpretation.
- Investigate evidence that supports and challenges a claim.
- Do not treat search ranking or hostname diversity as proof of source quality or independence.
- Separate facts, expert interpretation, opinion, prediction and unresolved questions.
- Make uncertainty and limitations visible.
- Treat insufficient evidence as a valid outcome; absence of evidence is not proof of falsity.
- Keep the interface minimal, understandable and accessible. Avoid unnecessary features and tools.

## Repository layout

- backend/: Python FastAPI application and current verification services
- frontend/: planned Next.js application; currently an unimplemented scaffold
- chrome-extension/: deferred browser-extension scaffold
- docs/PRODUCT_ARCHITECTURE.md: agreed product and technical architecture
- docs/REPOSITORY_AUDIT.md: current repository inventory and findings
- docs/MVP_HANDOFF.md: implementation boundary, security requirements and phase plan

## Current implementation status

The backend now includes input preparation, claim extraction, source retrieval, search-result research and evidence intelligence:

- POST /api/v1/investigations/prepare for search, URL and pasted-text input.
- Provider-backed extraction of pasted-text claims with exact-substring validation and bounded output.
- POST /api/v1/sources/retrieve for safe public URL retrieval.
- POST /api/v1/research/search for bounded search and source retrieval.
- Public-only DNS resolution, redirect revalidation, standard-port restrictions, response limits and robots.txt enforcement.
- HTML/XHTML/plain-text extraction with source metadata, platform labels, content hashes and explicit metadata-only/inaccessible states.
- POST /api/v1/evidence/analyze for source-by-source evidence assessment.
- Exact and near-duplicate content grouping, canonical URL relationship reporting and duplicate-assessment suppression.
- Support/contradiction/context/irrelevance assessments, source role, relevance, methodology, rationale and source passages.
- Exact-quotation validation, publication-age reporting, future-date warnings and explicit non-assessed states.
- Reports distinguish repeated content but do not claim that distinct sources are independent.
- Standard error envelopes, request IDs, baseline security headers and replaceable provider interfaces.
- Existing legacy verification endpoint, non-root Docker image and GitHub Actions workflow.

GitHub Actions run #83 passed 78 backend tests and built the backend Docker image: https://github.com/babzin/qundar/actions/runs/51457665610

The evidence-analysis endpoint does not produce the final verdict; that is phase 6. Source independence is not established by the current content deduplication. The source assessor has only been tested with deterministic mocks, not live Anthropic credentials.

PDF, image, video and transcript extraction are not implemented. Social platforms may return only metadata or restrict access; Qundar does not bypass those restrictions. The frontend remains empty, and persistence, authentication, rate limiting, end-to-end tests, deployment and monitoring are not implemented.

**Qundar is not yet a complete or production-ready product.** The unauthenticated endpoints have no rate limiting and must not be exposed publicly. Do not submit confidential information to configured external providers.

## Brand preservation

The existing Qundar name, slogan, logo and colour palette are to remain unchanged. Do not replace or approximate the existing brand identity during implementation.

## Development plan

The rebuild is organised into nine phases:

1. Repository audit and architecture — complete.
2. Core backend foundation — complete.
3. Input and claim extraction — complete.
4. Research and source retrieval.
5. Evidence intelligence.
6. Verification and reasoning.
7. Frontend and UX.
8. Integration, security and QA.
9. Deployment and production readiness.

See docs/PRODUCT_ARCHITECTURE.md for the detailed architecture and acceptance requirements. See docs/REPOSITORY_AUDIT.md for the inventory and known gaps.

## Security and privacy

Treat submitted claims, URLs, user sessions, API credentials and retrieved content as untrusted or sensitive inputs. Do not fetch arbitrary URLs until SSRF-resistant retrieval is implemented. Apply server-side validation, request limits, abuse protection, provider-cost controls and explicit retention/deletion rules before public exposure. Do not bypass platform access controls. Keep secrets out of source control and logs.

## Author

**Babs Ahmed** · [GitHub](https://github.com/babzin) · [LinkedIn](https://www.linkedin.com/in/babs-ahmed-581b5a270) · [X](https://x.com/Saintbabz)

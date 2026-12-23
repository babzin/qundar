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

The backend now includes input preparation, claim extraction, source retrieval and search-result research:

- Runtime configuration, explicit CORS validation, health endpoints and standard error envelopes.
- POST /api/v1/investigations/prepare for search, URL and pasted-text input.
- Provider-backed pasted-text claim extraction with exact-substring validation and bounded output.
- POST /api/v1/sources/retrieve for submitted public URLs.
- POST /api/v1/research/search for search plus bounded source retrieval.
- Public-only DNS resolution, redirect revalidation, standard-port restrictions, timeouts, response-size limits and robots.txt enforcement.
- HTML/XHTML/plain-text extraction with source metadata, platform labels, content hashes and explicit metadata-only/inaccessible states.
- Bounded concurrent retrieval, provider interfaces, request IDs and baseline security headers.
- Existing legacy verification endpoint using Serper snippets and Anthropic assessment.
- Non-root Docker image and GitHub Actions backend test/container build workflow.

GitHub Actions run #78 passed 64 backend tests and built the Docker image: https://github.com/babzin/qundar/actions/runs/51456967987

PDF, image, video and transcript extraction are not implemented. Social platforms may return only metadata or restrict access; Qundar does not bypass those restrictions. Search requires configured Serper credentials, and no live Serper or Anthropic request has been verified.

There is not yet a complete evidence-intelligence or final verdict pipeline. The frontend remains empty, and persistence, authentication, rate limiting, end-to-end tests, deployment and monitoring are not implemented.

**Qundar is not yet a complete or production-ready product.** The unauthenticated endpoints have no rate limiting and must not be exposed publicly. Claims and retrieved snippets are sent to configured providers; do not submit confidential information.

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

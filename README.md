# Qundar

**An evidence-led information verification and explanation product.**

Qundar helps people investigate factual claims, understand what available evidence establishes, and inspect the sources behind an explanation.

## How Qundar works

Qundar has two equally important ways to start an investigation:

1. **Search:** enter a question or factual claim.
2. **Paste a link:** submit a URL to an article, website or public social-media post found online.

Both paths should enter the same investigation pipeline. Qundar should retrieve accessible context, identify individual checkable claims, search for supporting and contradicting evidence, assess source provenance and independence, and explain the findings in plain language.

Public URLs are not always accessible to automated retrieval. Private, deleted, login-gated, blocked or unsupported content must be identified honestly. Users should be able to paste relevant text as a fallback. Qundar must never claim to have inspected content it could not access.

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

The repository contains an initial FastAPI backend foundation:

- Runtime configuration through environment variables and explicit CORS origin validation.
- Root, liveness and versioned API health endpoints.
- A claim-verification endpoint using Serper search snippets and an Anthropic assessment.
- Validation that model-referenced URLs were actually returned by search.
- Conservative verdict safeguards and insufficient-evidence responses.
- Bounded provider request timeouts and Anthropic retry settings.
- Standard API error envelopes that avoid echoing submitted values.
- Server-generated request IDs and baseline security response headers.
- Validated configuration for request, source and provider resource budgets.
- Provider interfaces that keep the verification logic independent of concrete vendor clients.
- A non-root Docker image and a GitHub Actions workflow that runs backend tests and builds the container.

GitHub Actions run #72 passed 24 backend tests and built the backend Docker image: https://github.com/babzin/qundar/actions/runs/51454911891

The current verification flow still assesses search-result snippets, not full article contents. Different hostnames do not prove independent ownership or reporting. The frontend, URL retrieval, social-platform adapters, atomic claim extraction, source deduplication, persistence, authentication, rate limiting, end-to-end testing, deployment and monitoring are not yet implemented.

**Qundar is not yet a complete or production-ready product.** The unauthenticated, un-rate-limited verification endpoint must not be exposed publicly. Claims and retrieved snippets are sent to the configured Serper and Anthropic providers; do not submit confidential information.

## Brand preservation

The existing Qundar name, slogan, logo and colour palette are to remain unchanged. Do not replace or approximate the existing brand identity during implementation.

## Development plan

The rebuild is organised into nine phases:

1. Repository audit and architecture — complete.
2. Core backend foundation — complete.
3. Input and claim extraction.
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

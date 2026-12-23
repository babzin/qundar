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

Qundar now has a working backend investigation workflow and a minimal Next.js frontend:

- Search questions and factual claims.
- Paste public website and social-media links for retrieval and claim extraction where content is accessible.
- Paste text as a fallback for inaccessible links.
- Retrieve source content safely, with public-only DNS resolution, redirect validation, robots.txt enforcement, timeouts and response-size limits.
- Assess supporting, contradicting and contextual evidence; detect repeated content; validate exact source quotations.
- Produce conservative claim verdicts or cited question answers, with explicit uncertainty and limitations.
- View source metadata, exact evidence passages, duplicate notices and inaccessible-source states.
- Use a responsive single-screen interface with loading, error, partial and insufficient-evidence states.

The frontend lives in `frontend/`. See [frontend setup](frontend/README.md) for local development and API configuration.

GitHub Actions run #92 passed 100 backend tests, backend and frontend Docker builds, frontend TypeScript type-checking and frontend production build: https://github.com/babzin/qundar/actions/runs/51460474992

Live provider integration, verdict calibration against labelled real-world cases, browser end-to-end tests, authentication, rate limiting, persistence, monitoring and deployment remain outstanding.

The tracked repository still has no usable original Qundar logo, confirmed slogan or brand colour tokens. No replacement logo or slogan was created and no brand palette was invented. The frontend currently uses system colours and displays the product name as plain text; original brand assets must be integrated verbatim when supplied.

**Qundar is not yet a complete or production-ready product.** Do not expose the unauthenticated API publicly until phase 8 security and abuse controls and phase 9 deployment acceptance are complete. Do not submit confidential information to configured external providers.



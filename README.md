# Qundar

**An evidence-led information verification and explanation product.**

Qundar helps people investigate factual claims, understand what available evidence establishes, and inspect the sources behind an explanation.

## How Qundar works

Qundar has two equally important ways to start an investigation:

1. **Search:** enter a question or factual claim.
2. **Paste a link:** submit a URL to an article, website or public social-media post found online.

Both paths enter the same investigation pipeline. Qundar retrieves accessible context, identifies individual checkable claims, searches for supporting and contradicting evidence, assesses source provenance and explains the findings in plain language.

Public URLs are not always accessible to automated retrieval. Private, deleted, login-gated, blocked or unsupported content is identified honestly. Users can provide relevant text as a fallback. Qundar must never claim to have inspected content it could not access.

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

- `backend/`: Python FastAPI application, investigation orchestrator, retrieval, research, evidence and reasoning services.
- `frontend/`: minimal Next.js application and browser acceptance tests.
- `docs/PRODUCT_ARCHITECTURE.md`: product and technical architecture.
- `docs/SECURITY.md`: security controls, deployment limitations and launch checklist.
- `docs/MVP_HANDOFF.md`: implementation status, acceptance evidence and remaining blockers.
- `chrome-extension/`: deferred; not part of the initial MVP.

## Current implementation status

The development branch now contains the full testable MVP workflow:

- Search questions and factual claims.
- Paste public website and social-media links for retrieval and claim extraction where content is accessible.
- Paste text as a fallback for inaccessible links.
- Safely retrieve public source content with DNS/IP checks, redirect revalidation, robots.txt handling, bounded timeouts and response limits.
- Extract individual claims from submitted text and accessible articles/posts.
- Search for relevant sources and assess supporting, contradicting and contextual evidence.
- Detect exact and near-duplicate content and avoid treating repeated reporting as independent confirmation.
- Validate source attribution and exact evidence quotations.
- Produce conservative, nuanced verdicts or cited plain-language answers.
- Display source metadata, evidence passages, retrieval limitations, uncertainty and inaccessible-source states.
- Provide a responsive one-screen interface with loading, error, partial and insufficient-evidence states.
- Enforce request-size limits, per-client rate limits, concurrency limits and per-investigation source/time budgets.
- Build non-root backend and frontend Docker images.
- Validate a local Docker Compose stack with loopback-only ports, health checks and container hardening.
- Provide separate liveness and provider-configuration readiness endpoints.

GitHub Actions run [#276](https://github.com/babzin/qundar/actions/runs/51465800041) passed:
- 109 backend tests and 9 subtests.
- Python dependency audit.
- Frontend npm dependency audit.
- Frontend TypeScript type-check.
- Frontend production build.
- Six Playwright browser end-to-end tests, including mobile overflow and inaccessible social-link fallback.
- Backend and frontend Docker image builds.

## Security, privacy and remaining limitations

- The initial MVP is anonymous; accounts, authentication, persistent history and a database are intentionally deferred.
- The in-memory rate limiter and concurrency semaphore are process-local. The initial deployment must use one API worker/replica until a shared limiter or trusted edge rate limiting is configured.
- Live Serper and Anthropic requests have not been tested with real credentials. Provider model availability and actual spend controls still need a credentialed smoke test.
- Verdict rules have not been calibrated against a labelled real-world evaluation dataset.
- Source independence is not established by hostname or content grouping alone.
- No external penetration test or independent security audit has been completed.
- Qundar has not been deployed.

See [Security and launch requirements](docs/SECURITY.md) and the [MVP handoff](docs/MVP_HANDOFF.md).

## Brand preservation

The product name remains Qundar. No slogan or logo was created, replaced or rewritten, and no brand palette was invented. The tracked repository does not contain a usable original Qundar logo, confirmed slogan or colour tokens. The frontend therefore uses browser/system colours and displays the product name as text only; original brand assets must be integrated verbatim when their source files and values are available. Existing favicon/logo placeholders were left untouched.

**The nine code-side phases are complete on the development branch, but Qundar is not yet production-ready or publicly deployed.** Final production acceptance still requires valid provider credentials, a confirmed deployment target, live provider smoke tests, deployment-specific security review and verdict evaluation against labelled real-world cases.

## Run locally with Docker Compose

1. Copy `.env.example` to `.env`.
2. Add valid Serper and Anthropic credentials and a model name to `.env`.
3. Run `docker compose config --quiet`.
4. Start the application with `docker compose up --build -d`.
5. Open http://127.0.0.1:3000.

The API liveness check is http://127.0.0.1:8000/healthz. Configuration readiness is http://127.0.0.1:8000/readyz. Without provider credentials, the UI can load but investigations will not run. Stop the stack with `docker compose down`.

For frontend-only development, see [frontend setup](frontend/README.md). Backend variables are documented in `backend/.env.example`.

## Deployment documentation

- [Deployment guide](docs/DEPLOYMENT.md)
- [Production acceptance checklist](docs/PRODUCTION_CHECKLIST.md)
- [Security controls and limitations](docs/SECURITY.md)

## Author

**Babs Ahmed** · [GitHub](https://github.com/babzin) · [LinkedIn](https://www.linkedin.com/in/babs-ahmed-581b5a270) · [X](https://x.com/Saintbabz)

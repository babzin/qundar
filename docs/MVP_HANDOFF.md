# Qundar MVP handoff

## Current state

Qundar has an initial Python 3.12 + FastAPI backend implementation on the branch
`feat/fastapi-mvp-foundation`. The work is proposed in draft PR
[#3](https://github.com/babzin/qundar/pull/3).

This is a limited backend MVP foundation, not a complete product and not a
production-ready verification service. The frontend and browser extension are
still scaffolds.

## Implemented and checked

- Root, liveness, and versioned API health endpoints.
- `POST /api/v1/verify` with request validation.
- Serper search integration with bounded HTTP timeouts and a capped result count.
- Filtering of malformed, non-HTTP(S), and credential-bearing search-result URLs.
- Anthropic assessment with bounded request timeouts and retries.
- Server-side checks that assessment references match URLs returned by search.
- Conservative verdict safeguards based on assessed source hostnames.
- Explicit insufficient-evidence responses when attribution or diversity checks fail.
- Explicit CORS origin validation, including wildcard-host and malformed-port rejection.
- A minimal runtime dependency list containing only packages used by the current API.
- Non-root Docker image and Docker build in GitHub Actions.
- Automated unit tests for API behavior, configuration, search parsing, provider setup,
  source attribution, verdict safeguards, and bounded search result counts.

GitHub Actions run [#58](https://github.com/babzin/qundar/actions/runs/49414186184)
passed on backend commit `4e319b092d477268102e50c0045605bb5fbf392f`: all 19 backend
tests passed and the Docker image built successfully. Provider tests use deterministic
mocks; live Serper and Anthropic requests have not been verified with real credentials.

The search client assesses result snippets, not full article contents. Hostname
diversity is only a heuristic: separate hostnames do not prove independent
ownership, reporting, or evidence.

## Not implemented

- Full-source retrieval or extraction.
- Frontend application behavior.
- Chrome extension behavior.
- Database persistence, accounts, authentication, or verification history.
- Distributed rate limiting, abuse prevention, and provider-cost controls.
- Live Serper and Anthropic integration tests using real credentials.
- End-to-end tests, load tests, deployment, monitoring configuration, or an external
  security review.

## Security and privacy boundaries

- Do not expose the verification endpoint publicly until authentication or an
  appropriate access policy, rate limiting, abuse controls, and provider-cost limits
  are implemented.
- CORS is a browser-origin policy, not authentication or API access control.
- Claims and retrieved snippets are sent to the configured Serper and Anthropic
  providers. Do not send confidential or sensitive information.
- Do not fetch arbitrary search-result URLs directly. Full-source retrieval needs an
  SSRF-resistant design, including DNS and redirect handling, private/reserved address
  protections, strict timeouts, and response size/type limits.
- Treat all model assessments as fallible analysis of limited evidence, not proof of
  truth. Do not use the output as the sole basis for consequential decisions.

## Recommended next work

1. Design and test SSRF-resistant source retrieval before adding article fetching.
2. Add request abuse and provider-cost controls appropriate to the deployment model.
3. Run a credentialed provider smoke test without exposing secrets in logs or CI output.
4. Add end-to-end tests for provider failures, malformed model output, and request limits.
5. Implement persistence and authentication only after deciding data-retention and privacy
   requirements.
6. Build the frontend and browser extension against the verified API contract.
7. Complete a security review and deployment checks before any public launch.

## Handover decision

Keep PR #3 as a draft until the repository owner has reviewed it. Do not merge it into
`main` without explicit approval. The current branch can be used as the starting point
for the next Qundar development phase.

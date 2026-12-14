# Qundar

**A digital claim-verification product concept focused on evidence discovery and transparent source trails.**

Qundar is intended to help users inspect claims by comparing available reporting and references, then presenting the supporting evidence in a readable format.

## Product direction

The portfolio describes the intended product around these areas:

- Multi-source claim research and evidence comparison
- Content fingerprinting to recognise repeated material
- A browser extension for bringing verification into the browsing experience
- Verdict and source-trail interfaces that make evidence easier to inspect

These are product goals and portfolio-level descriptions. They should not be interpreted as proof that the workflows are currently implemented or deployed.

## Repository layout

- `backend/`: Python FastAPI application and verification services
- `frontend/`: planned web application structure
- `chrome-extension/`: planned browser-extension structure
- `docs/MVP_HANDOFF.md`: current implementation boundary, security notes, and recommended next work
- `docker-compose.yml`: development orchestration placeholder

## Current implementation status

The repository currently contains an initial FastAPI application and a limited claim-verification flow:

- Runtime configuration through environment variables and explicit CORS origin validation
- Root, liveness and versioned API health endpoints
- A claim-verification endpoint using Serper search snippets and an Anthropic assessment
- Validation that model-referenced URLs were actually retrieved
- Directional verdict safeguards requiring matching assessments from at least two distinct hostnames
- An insufficient-evidence response when search, source attribution or source diversity is inadequate
- Unit tests for endpoints, evidence attribution, search-result filtering, source diversity, CORS settings, and bounded search result counts
- Bounded provider request timeouts and Anthropic retry settings
- A non-root Docker image definition and a GitHub Actions workflow that runs tests and builds the container
- A minimal runtime dependency list, with unimplemented database, queue, scraper, and monitoring packages intentionally deferred

The verification flow searches public result snippets through Serper and asks Anthropic to assess those snippets. It checks that model-referenced URLs were actually retrieved and applies conservative source-diversity checks before returning a directional verdict. Provider credentials and a model name must be configured through environment variables.

This is a limited snippet-based assessment, not full-article verification. Different hostnames do not prove independent ownership or reporting. Submitted claims and retrieved snippets are sent to the configured Serper and Anthropic providers; do not submit confidential information. Database persistence, authentication, user history, full-text source extraction, frontend and browser extension are not implemented yet. **All 19 backend tests and the Docker image build passed** in [GitHub Actions run 58](https://github.com/babzin/qundar/actions/runs/49414186184). Live Serper/Anthropic provider integration has not yet been tested with real credentials.

This remains an incomplete MVP build, not a production service. The verification endpoint has no authentication or rate limiting and must not be exposed publicly yet. Do not rely on its output for consequential decisions.

## Security and privacy considerations

Treat submitted claims, source URLs, user sessions, API credentials and content metadata as untrusted or sensitive inputs. Keep secrets out of source control, validate server-side requests, apply access controls and rate limits before public exposure, and make evidence provenance visible to users. Do not fetch arbitrary search-result URLs until an SSRF-resistant retrieval design is implemented.

## Author

**Babs Ahmed** · [GitHub](https://github.com/babzin) · [LinkedIn](https://www.linkedin.com/in/babs-ahmed-581b5a270) · [X](https://x.com/Saintbabz)

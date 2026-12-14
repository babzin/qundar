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

- `backend/`: planned Python API and service structure
- `frontend/`: planned web application structure
- `chrome-extension/`: planned browser-extension structure
- `docker-compose.yml`: development orchestration placeholder

## Current implementation status

The implementation branch now contains an initial FastAPI application and a limited claim-verification flow:

- Runtime configuration through environment variables and explicit CORS origin validation
- Root, liveness and versioned API health endpoints
- A claim-verification endpoint using Serper search snippets and an Anthropic assessment
- Validation that model-referenced URLs were actually retrieved
- An insufficient-evidence response when search or source attribution is inadequate
- Unit tests for endpoints, evidence attribution, search-result filtering and CORS settings
- A non-root Docker image definition and a GitHub Actions backend test workflow

The backend now includes an initial claim-verification endpoint that searches for public result snippets and asks an AI provider to assess those snippets. The endpoint validates that model-referenced URLs were among the retrieved results and reports when evidence is insufficient. Provider credentials and a model name must be configured through environment variables.

This is a limited snippet-based assessment, not full-article verification. Submitted claims and retrieved snippets are sent to the configured Serper and Anthropic providers; do not submit confidential information. Database persistence, authentication, user history, full-text source extraction, frontend and browser extension are not implemented yet. Backend unit tests have passed in GitHub Actions; the container build and live provider integration have not been verified.

This remains an incomplete MVP build, not a production service. Do not rely on it for consequential decisions.

## Security and privacy considerations

A future implementation should treat submitted claims, source URLs, user sessions, API credentials and content metadata as untrusted or sensitive inputs. Keep secrets out of source control, validate server-side requests, apply access controls and rate limits, and make evidence provenance visible to users.

## Author

**Babs Ahmed** · [GitHub](https://github.com/babzin) · [LinkedIn](https://www.linkedin.com/in/babs-ahmed-581b5a270) · [X](https://x.com/Saintbabz)

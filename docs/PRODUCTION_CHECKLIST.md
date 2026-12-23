# Qundar production acceptance checklist

## Configuration
- [ ] Set production environment and exact frontend CORS origin.
- [ ] Configure valid Serper and Anthropic credentials in the backend secret manager.
- [ ] Confirm the Anthropic model name is available to the account.
- [ ] Build the frontend with the public HTTPS API URL.
- [ ] Keep provider credentials out of browser bundles, logs and source control.

## Network and runtime
- [ ] HTTPS is enabled for frontend and API.
- [ ] API is behind a managed reverse proxy/load balancer.
- [ ] Forwarded headers are trusted only from known proxy addresses.
- [ ] One backend worker/replica is used until shared rate limiting is deployed.
- [ ] Platform request-size and edge rate limits are enabled.
- [ ] Liveness and readiness endpoints are monitored.
- [ ] Container restart, graceful shutdown and resource limits are verified.

## Functional acceptance
- [ ] Run a real search-question investigation with provider credentials.
- [ ] Run a factual-claim investigation with provider credentials.
- [ ] Verify a publicly accessible article URL.
- [ ] Verify a public social-media URL that is accessible to the retrieval layer.
- [ ] Verify an inaccessible/private/deleted URL is labelled inaccessible, not verified.
- [ ] Paste text from an inaccessible post and complete an investigation.
- [ ] Inspect source links, exact evidence passages, publication metadata and limitations.
- [ ] Confirm insufficient evidence is returned when evidence is inadequate.
- [ ] Confirm provider failures and timeouts produce safe, actionable errors.

## Trust, privacy and operations
- [ ] Review the privacy notice explaining that submitted claims and retrieved content are sent to configured external providers.
- [ ] Review provider terms and data-processing requirements.
- [ ] Set provider spend alerts/quotas where available.
- [ ] Verify logs contain request IDs but not submitted content or secrets.
- [ ] Complete deployment-specific security review and penetration testing.
- [ ] Calibrate verdict thresholds against a labelled evaluation set.
- [ ] Confirm the owner-provided Qundar logo, slogan and colours are preserved when their original source assets are integrated.

Do not mark Qundar production-ready until the applicable checks above have evidence. A successful container build alone is not deployment acceptance.

# Qundar security and abuse controls

## Implemented controls

- Exact-origin CORS configuration; wildcard origins and credentialed CORS are not enabled.
- Server-side provider credentials. The browser receives only the public API base URL.
- Public-only source retrieval with DNS/IP checks, redirect revalidation, restricted schemes/ports, bounded timeouts and response sizes, and robots.txt handling.
- Request body limit of 600 KB, with both declared-length checks and streamed-byte enforcement.
- Per-client-peer sliding-window rate limits: 10 requests per minute across expensive API routes, with a stricter 5 investigations per minute.
- A shared in-process semaphore limiting expensive investigation work to three concurrent requests.
- Per-investigation budgets: up to three claims, five research sources per claim, fifteen total research sources and a 180-second request deadline.
- Request IDs, non-echoing validation errors, no-store API responses and baseline security headers.
- Frontend Content Security Policy, frame restrictions, no-sniff, referrer and permissions policies.
- Python and npm dependency audits in CI.
- Automated API, security-control and browser acceptance tests.

## Important deployment limitation

The rate limiter and concurrency semaphore are in-memory and local to one application process. They reset on restart and are not shared between workers or replicas. The backend container currently runs one Uvicorn worker. Keep the initial deployment to one API process/replica, or add a shared rate-limit store or trusted edge rate limiting before scaling horizontally.

Rate limits use the direct peer address exposed by the ASGI server. Do not trust arbitrary `X-Forwarded-For` values. If deploying behind a reverse proxy, configure forwarded-header trust only for the proxy's known IPs/CIDRs and verify the resulting client address.

These controls reduce accidental and basic abusive usage; they are not a substitute for account-based quotas, a shared limiter, or a professional security review.

The API exposes `/healthz` for liveness and `/readyz` for configuration readiness. Readiness checks only that the search key, reasoning key and model name are configured; it does not contact providers or prove that credentials are valid.

## Required before public launch

1. Set `QUNDAR_ENVIRONMENT=production`.
2. Set `QUNDAR_CORS_ORIGINS` to the exact HTTPS frontend origin(s); do not use wildcards.
3. Set Serper and Anthropic credentials only in the backend secret manager/environment.
4. Set `NEXT_PUBLIC_QUNDAR_API_URL` to the HTTPS API base URL at frontend build time.
5. Keep one API worker/replica until a shared limiter or edge rate-limit policy is in place.
6. Configure and test trusted proxy headers, TLS termination, platform request limits and health checks.
7. Run credentialed provider smoke tests and confirm provider model availability and spend controls.
8. Review privacy disclosures for the fact that submitted claims and retrieved content are sent to configured external providers.
9. Complete a deployment-specific security review and verify backups/retention only if persistence is introduced.
10. Use the root Docker Compose file for local validation only; it binds services to loopback and does not provide public TLS termination.

## Known product/security limitations

- No user accounts or authentication are implemented; the initial interface is anonymous.
- The in-memory limiter is IP/peer based and can be bypassed by distributed clients.
- Live Serper and Anthropic requests have not been verified with production credentials.
- Verdict thresholds have not been calibrated against a labelled real-world dataset.
- Source independence is not established by hostnames or content grouping alone.
- Private, deleted, login-gated or platform-restricted social posts may be inaccessible. Qundar must label those cases and offer text input rather than claim to have inspected them.
- No external penetration test or independent security audit has been completed.

# Qundar deployment guide

## Local Docker Compose

Requirements: Docker Engine and the Docker Compose plugin.

1. Copy the example environment file:

   ```bash
   cp .env.example .env
   ```

2. Add valid `QUNDAR_SERPER_API_KEY`, `QUNDAR_ANTHROPIC_API_KEY` and `QUNDAR_ANTHROPIC_MODEL` values to `.env`. Keep the file private and out of version control.
3. Confirm `QUNDAR_CORS_ORIGINS=http://localhost:3000` and `NEXT_PUBLIC_QUNDAR_API_URL=http://localhost:8000/api/v1` for local use.
4. Validate the Compose configuration and start both containers:

   ```bash
   docker compose config --quiet
   docker compose up --build -d
   ```

5. Open http://localhost:3000.

The API liveness endpoint is http://localhost:8000/healthz. The readiness endpoint is http://localhost:8000/readyz. Readiness checks whether provider credentials and a model name are configured; it does not make external requests or prove provider connectivity. Without provider configuration, the frontend can load but investigations return a configuration error.

Stop the stack with `docker compose down`. No database or persistent volume is required by the current MVP.

## Public deployment requirements

No cloud provider or deployment target is selected, and Qundar has not been deployed. Before choosing a host:

- Use a platform that supports the included Dockerfiles, HTTPS, environment secrets, health checks and outbound HTTPS requests.
- Publish the frontend through HTTPS.
- Expose the API through an HTTPS reverse proxy or managed load balancer. Do not expose the plain HTTP container port directly to the public internet.
- Set `QUNDAR_ENVIRONMENT=production`.
- Set `QUNDAR_CORS_ORIGINS` to the exact frontend origin, for example `https://qundar.example`. Do not use wildcard origins.
- Build the frontend with `NEXT_PUBLIC_QUNDAR_API_URL` set to the public HTTPS API base URL, for example `https://api.qundar.example/api/v1`. This value is public and embedded in the browser bundle.
- Store Serper and Anthropic credentials in the host's secret manager. Never put them in frontend variables or source control.
- Keep the backend at one worker and one replica until the process-local rate limiter and semaphore are replaced by shared controls or trusted edge rate limiting.
- Configure forwarded client-address headers only for known trusted proxy IPs/CIDRs. Do not trust arbitrary `X-Forwarded-For` values.
- Configure platform-level request limits, TLS, logs, alerts and provider-spend controls.
- Verify `/healthz` and `/readyz` after deployment, then perform credentialed smoke tests.

## Deployment status and limitations

The Dockerfiles and Compose configuration are build-tested, but no deployment has been performed. Live Serper and Anthropic requests have not been tested with production credentials. The current in-memory rate limiter resets on restart and is not shared across processes. There is no authentication, database, persistent history or monitoring backend.

See [SECURITY.md](SECURITY.md) and [PRODUCTION_CHECKLIST.md](PRODUCTION_CHECKLIST.md) before any public launch.

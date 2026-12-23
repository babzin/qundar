# Qundar frontend

## Local development

1. Install Node.js 22 or later.
2. Copy `.env.example` to `.env.local`.
3. Set `NEXT_PUBLIC_QUNDAR_API_URL` to the backend API base URL. The default is `http://localhost:8000/api/v1`.
4. Install and start the frontend:

```bash
npm install
npm run dev
```

Open http://localhost:3000.

The backend must be running and its configured CORS origins must include the frontend origin. From the backend directory, install the requirements and run:

```bash
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Production checks

```bash
npm run typecheck
npm run build
npm start
```

## Container

The API base URL is embedded into the browser bundle at build time. Set it when building the image:

```bash
docker build --build-arg NEXT_PUBLIC_QUNDAR_API_URL=https://api.example.com/api/v1 -t qundar-web .
docker run --rm -p 3000:3000 qundar-web
```

Never put Serper, Anthropic or other provider credentials in `NEXT_PUBLIC_*` variables. The browser only receives the public API base URL.

## Brand constraint

Do not create or replace the Qundar slogan, logo or colour palette. The current repository has no usable source logo or confirmed brand tokens. The frontend uses system colours and displays the product name as text until the original brand assets are supplied.

## Browser end-to-end tests

Install the Chromium browser once, then run:

```bash
npx playwright install chromium
npm run e2e
```

The E2E suite starts a local mock API and the production Next.js server. It verifies the search page, question-answer flow, pasted-link flow and text fallback without making paid provider requests.

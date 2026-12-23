# Qundar product and technical architecture

**Status:** All nine code-side phases implemented on the development branch; production acceptance remains outstanding  
**Repository:** https://github.com/babzin/qundar  
**Implementation branch:** feat/production-mvp-hardening  
**Product name:** Qundar

## 1. Product definition

Qundar is an evidence-led information verification and explanation product. It helps people investigate factual claims encountered in search, articles and public online/social content. It must show what available evidence establishes, what challenges a claim, what remains uncertain, and where the evidence came from.

Qundar is not an infallible truth detector and is not merely a general-purpose chatbot. Its value is a repeatable investigation process, traceable evidence and clear explanations.

### Core user promise

A user can either:
1. Search by entering a question or factual claim.
2. Paste a URL found online, including a public social-media post, article, blog or video page.

Both paths enter the same investigation and evidence pipeline. A user should not need to understand AI or fact-checking to use the product.

## 2. Non-negotiable product and brand constraints

- Preserve the existing product name: **Qundar**.
- Do not change, replace, rewrite, approximate or invent the existing slogan, logo or colour palette.
- Do not import another project's branding.
- The currently inspected tracked repository does not contain a usable Qundar logo asset, confirmed slogan, or brand colour tokens: tracked frontend icon/image files are zero-byte placeholders and the frontend stylesheet is empty. The exact existing brand identity must therefore be treated as locked, not redesigned. Any owner-provided brand assets/tokens found later must be reused verbatim.
- The previously suggested headline “Know what's true. Understand why.” is not an approved replacement slogan and must not be substituted for the existing slogan.
- Keep the interface minimal, calm, readable and accessible. Do not add decorative complexity, unnecessary tools, modes, dashboards or social features.

## 3. Product scope

### Required for the MVP

- Search and investigate a question or factual claim.
- Accept a pasted URL as an alternative entry path.
- Retrieve and inspect accessible article and public social-media content where technically and legally permitted.
- Explain clearly when a source cannot be accessed (private, deleted, login-gated, blocked, unsupported or otherwise unavailable); never imply that inaccessible content was inspected.
- Allow the user to provide relevant text as a fallback. Image/transcript support must only be exposed when implemented and tested.
- Extract distinct, checkable claims from submitted material and assess them separately.
- Search for evidence that supports, contradicts and contextualises each claim.
- Retrieve full source content where safe and feasible; search snippets alone are not sufficient for a conclusive verification.
- Assess source relevance, authority, recency, methodology, provenance and independence.
- Detect exact/near duplicate content and syndication so repeated copies are not counted as independent confirmation.
- Produce a concise answer first, followed by a plain-language explanation, evidence, conflicting information and limitations.
- Provide source titles, links, publication dates when available, and clear attribution for material findings.
- Distinguish facts, expert interpretation, opinion, prediction and unresolved questions.
- Use a conservative “insufficient evidence” outcome when the evidence cannot support a defensible conclusion.
- Work responsively on mobile and desktop, with accessible controls and understandable loading/error states.
- Apply request limits, provider budgets, safe retrieval and privacy-conscious handling before public exposure.

### Explicitly deferred

- Browser extension.
- Social network, comments, public profiles or community features.
- Elaborate user dashboard and analytics.
- Gamification, chat characters, multiple AI modes or unnecessary tools.
- Mandatory accounts for basic one-off verification.
- Background queues, Redis and Celery unless measured workload demonstrates a need.
- Automated image/video understanding unless a safe, tested and affordable implementation is available.

## 4. User experience

### Homepage

One primary input accepts either a question/claim or a URL. The system detects the input type and routes it appropriately. The page should make the two supported actions obvious without forcing users through a mode selector.

The homepage contains only the existing brand identity, a short explanation of the product, the primary input/action and minimal supporting navigation. Preserve the original slogan, logo and colours.

### Investigation result

Present information progressively:

1. **Direct finding:** the verdict or an explicit insufficient-evidence state, plus a short answer.
2. **What was checked:** the exact claim(s) extracted, including relevant context.
3. **Why:** a plain-language explanation of the reasoning.
4. **Evidence supporting the claim:** source and relevant evidence.
5. **Evidence challenging or qualifying the claim:** source and relevant evidence.
6. **Source context:** original/secondary source, publication date, methodology and independence caveats where known.
7. **Limitations:** inaccessible sources, missing data, uncertainty and scope boundaries.

Users should be able to inspect original sources. Do not hide caveats behind a confidence gauge or imply that a model-generated score is calibrated.

### Verdict vocabulary

Use nuanced labels rather than only TRUE/FALSE:

- Supported
- Mostly supported
- Misleading
- Unsupported
- Contradicted
- Insufficient evidence
- Outdated

The verdict must be defined consistently in code and documentation. “Unsupported” means the available evidence does not support the claim; it must not automatically mean the claim is false. “Insufficient evidence” means there is not enough reliable evidence to reach a conclusion.

## 5. Investigation lifecycle

The same orchestrator handles both input routes.

1. **Accept and validate:** enforce input length, URL syntax, supported schemes and request budgets.
2. **Classify:** distinguish a question/claim from a URL and identify the submitted content type.
3. **Acquire context:** for a URL, safely retrieve accessible content and metadata; for a search query, preserve the user's original wording.
4. **Extract claims:** identify atomic, factual, checkable statements and preserve surrounding context. Flag opinions, predictions and vague claims rather than forcing a verdict.
5. **Plan research:** create targeted queries for each claim, including queries intended to find counter-evidence and original/primary material.
6. **Discover sources:** search for relevant official records, primary documents, research, expert material and credible reporting.
7. **Retrieve sources:** safely obtain full text or relevant passages when available. Retain snippets only as a clearly labelled limited-evidence fallback.
8. **Normalise and deduplicate:** canonicalise URLs, fingerprint content, cluster syndicated/near-duplicate material and identify likely shared origins.
9. **Assess evidence:** record relevance, stance, provenance, source quality, recency, methodology, independence and limitations.
10. **Reason claim by claim:** compare the evidence, account for contradictions and avoid conclusions stronger than the evidence.
11. **Validate attribution:** every cited source must exist in the retrieved source set; every evidence statement must be traceable to source material.
12. **Explain:** produce the direct finding, reasoning, evidence, context and limitations in plain language.
13. **Return a structured report:** include the input, extracted claims, sources, evidence assessments, verdicts and processing limitations.

The LLM is an assistant to the pipeline, not the source of truth. Deterministic validation and provenance checks must constrain its output.

## 6. Logical architecture

### Frontend

- Next.js App Router and TypeScript, consistent with the existing planned directory layout.
- Minimal responsive application with one shared search/link input.
- Typed API client and explicit loading, empty, error, inaccessible-source and insufficient-evidence states.
- Accessible semantic HTML, keyboard operation, visible focus and sensible contrast using the existing brand tokens.
- No invented branding or unimplemented controls.

### Backend

- Python 3.12 and FastAPI.
- Pydantic request/response contracts.
- A single investigation orchestrator coordinating small, testable services.
- Provider adapters for search and language-model assessment; credentials and model names remain environment-configured.
- Search provider and model provider must be replaceable behind interfaces. Do not hardwire the entire product to one vendor.
- Reuse the existing Serper and Anthropic adapters where they remain correct, but do not mistake their current snippet-only implementation for the final engine.
- Add a retrieval adapter with strict SSRF protections before fetching submitted URLs or search-result pages.
- Avoid adding databases, queues, caches or monitoring dependencies until the relevant feature is implemented and tested.

### Core service boundaries

- Input: classify and validate search/claim/URL input.
- Claim extraction: extract atomic checkable claims and contextual metadata.
- Search: discover candidate sources through provider adapters.
- Retrieval: safely retrieve submitted pages and candidate source content.
- Normalisation: parse metadata, normalise URLs and extract text.
- Deduplication: fingerprint and cluster repeated/syndicated content.
- Evidence: structure source passages, provenance and evidence stance.
- Source assessment: evaluate quality, relevance, recency and independence with explicit caveats.
- Reasoning: compare evidence and select a defensible verdict.
- Reporting: validate citations and build the user-facing explanation.
- Orchestration: coordinate the lifecycle, enforce budgets and record stage outcomes.

These are logical boundaries, not a requirement to create a large microservice system. Keep deployment as a small modular monolith for the MVP.

## 7. Data contracts (conceptual)

The public API should expose a unified investigation request that accepts exactly one primary input form: a search query/claim or a URL. Text pasted directly as a fallback can be supported as a third explicit input type. Reject ambiguous combinations rather than guessing.

An investigation report should contain:

- Investigation ID.
- Input type and submitted input.
- Status and stage-level processing outcome.
- Claims: claim text, context, checkability and per-claim verdict.
- Summary: concise direct finding.
- Explanation: plain-language reasoning.
- Evidence: source ID, URL, title, publisher, dates, retrieved excerpt, stance, relevance rationale and retrieval status.
- Source relationships: duplicate/syndication/shared-origin relationships and their basis.
- Limitations: missing, inaccessible, conflicting or incomplete evidence.
- Verdict and a documented verdict definition.
- Timestamps and provider/model metadata needed for auditability, without leaking secrets.

Do not expose private chain-of-thought. Store and return concise, evidence-grounded rationales and traceable source references, not hidden internal reasoning.

## 8. Source retrieval and security requirements

Arbitrary URL fetching is a high-risk boundary. Before any fetch implementation is enabled:

- Allow only HTTP and HTTPS; reject credentials in URLs and unsupported schemes.
- Resolve DNS and block loopback, private, link-local, multicast, reserved and otherwise non-public IP ranges.
- Defend against DNS rebinding by validating the actual connection destination, not only an initial DNS lookup.
- Revalidate every redirect destination and enforce a small redirect limit.
- Restrict ports, connection/read/total timeouts, response sizes and content types.
- Do not execute JavaScript, browser automation or downloaded active content on the server as part of basic retrieval.
- Parse HTML/PDF with maintained libraries and resource limits; reject unsupported or oversized content safely.
- Avoid forwarding internal headers, cookies or credentials to submitted hosts.
- Treat all retrieved content as untrusted data and protect model prompts against prompt injection.
- Respect applicable platform terms, robots policies, copyright and privacy constraints. Do not bypass login walls, private-account restrictions, paywalls or access controls.
- Make social-platform access adapter-based and honest about coverage. Public URL does not guarantee public machine access.
- Provide a user-pasted-text fallback when the original content cannot be accessed, and label the basis of assessment accordingly.

## 9. Evidence integrity requirements

- A source hostname is not proof of editorial or ownership independence.
- Multiple copies of one wire report or press release count as one underlying evidence origin for independence analysis.
- Primary sources should be preferred when they directly establish the relevant fact, while recognising that primary sources can also be incomplete or self-interested.
- Publication date and event date must not be conflated.
- A source's reputation alone does not prove that a particular statement is accurate.
- Search ranking is not evidence quality.
- Evidence must be relevant to the exact claim and its time/context.
- Separate what a source explicitly says from what the system infers.
- A citation must point to a source actually retrieved or otherwise directly inspected. Never invent URLs, titles, quotations or dates.
- If evidence is thin, inaccessible or contradictory, say so and return insufficient evidence where appropriate.
- Confidence values must not be shown as calibrated probabilities unless a calibration method has been established and tested.

## 10. Privacy, abuse and operations

- Do not require accounts for a basic one-off investigation unless a later, explicit product decision justifies them.
- Do not retain submitted links, pasted text or reports indefinitely by default.
- Define retention and deletion behaviour before adding persistent history or shareable reports.
- Do not log API keys, full private user content or unnecessary URL query parameters.
- Apply request-size limits, per-IP/user rate limits, concurrency limits, provider timeouts, retry bounds and per-investigation source/token/cost budgets.
- Fail closed when provider credentials or protective controls required for a public deployment are absent.
- Provide health/liveness checks without exposing secrets or claiming downstream readiness that was not checked.
- Use environment-based secrets and a non-root container.
- Do not deploy, spend money, or enable paid provider usage without explicit authorisation.

## 11. Existing implementation to reuse and improve

The current repository contains an initial FastAPI implementation with:
- Environment-backed configuration and explicit CORS-origin validation.
- Root and health endpoints.
- A claim verification endpoint.
- Serper search-result snippet discovery.
- Anthropic structured assessment.
- Exact URL attribution checks against retrieved search results.
- Conservative source-diversity checks.
- A non-root backend Dockerfile and backend GitHub Actions workflow.
- Unit tests for the current API, configuration, provider adapters and verification logic.

This is a useful backend foundation. It is not the finished architecture: the current verification is snippet-based, hostname diversity is a weak independence heuristic, URL retrieval is absent, and there is no working frontend, persistence, authentication, rate limiting or end-to-end workflow.

Preserve useful working code and strengthen it incrementally. Do not rewrite for novelty.

## 12. Phase plan and acceptance gates

1. **Repository audit and architecture:** inventory all files, identify actual implementation and gaps, lock product/brand constraints, document the target architecture and branch strategy.
2. **Core backend foundation:** establish modular contracts, configuration, orchestration entry points, validation, errors, request budgets and safe public API boundaries.
3. **Input and claim extraction:** support query/claim, URL and pasted-text paths; identify and contextualise multiple checkable claims.
4. **Research and source retrieval:** targeted search, SSRF-resistant retrieval, metadata extraction, platform-aware accessibility handling and provenance.
5. **Evidence intelligence:** source quality, recency, independence, duplicate/syndication detection and support/contradiction evidence records.
6. **Verification and reasoning:** conservative claim-by-claim verdicts, contradiction handling, insufficient-evidence safeguards and citation validation.
7. **Frontend and UX:** minimal responsive search/link experience and clear result presentation, preserving the original brand identity.
8. **Integration, security and QA:** real workflow tests, adversarial URL/content tests, provider failure tests, accessibility, mobile and performance checks.
9. **Deployment and production readiness:** deployment configuration, secrets, monitoring, operational docs and final acceptance testing.

A phase is complete only when its code/documentation is committed on the working branch and its acceptance checks are evidenced. Do not mark the whole product production-ready until phase 9 acceptance passes.

## 13. Decisions deliberately left open

Do not invent answers or add dependencies before evidence is available for:
- Exact existing Qundar slogan, logo source file and brand colour tokens (must be preserved).
- Which free/paid search and language-model providers can actually be used with available credentials and acceptable costs.
- Whether any persistent storage is required for the initial release, and the retention model.
- Social platform coverage based on permitted and reliable public retrieval mechanisms.
- Whether PDF, image or video transcript extraction is affordable and reliable enough for the MVP.
- Production hosting choice and its current free-tier limits.

These decisions must be resolved using repository evidence, available credentials and tested capabilities, without incurring charges or bypassing platform restrictions.


## Phase 4 implementation notes

Source retrieval uses a public-only DNS resolver and passes validated resolved addresses to the HTTP connector. It blocks non-public destinations, disables environment proxy inheritance and automatic redirects, revalidates redirects, restricts ports and content types, streams responses under a byte limit, and enforces timeouts.

The retriever consults robots.txt before fetching a page: explicit disallow rules are honoured, inaccessible robots policies fail closed, and a missing robots file is treated as no published policy. It extracts HTML, XHTML and plain text, records source metadata, a content hash, platform classification and explicit limitations.

Public social URLs may yield full visible text, metadata-only content or an inaccessible result. Metadata-only retrieval must never be presented as a full post or video transcript. PDF, image, video and transcript extraction remain deferred. Search research retrieves a bounded number of Serper candidates concurrently and keeps snippets separate from retrieved page content. Failed retrievals remain explicitly inaccessible.


## Phase 5 implementation notes

The evidence-intelligence layer groups exact duplicates and high-similarity long-form content using content hashes and five-word-shingle SimHash. It reports shared canonical URLs separately and does not treat hostname diversity or content-group counts as proof of independent reporting. Repeated copies are not assessed twice.

For each accessible source, the evidence assessor returns a source stance, model-assessed source role, relevance, methodology status, concise rationale and candidate passages. Every candidate quotation is checked against the exact source text supplied to the model; invalid quotations are discarded. A supporting, contradicting or contextual stance without a valid passage is not accepted as usable evidence.

Reports include publication age, retrieval/extraction limitations, duplicate relationships and explicit provider-error/inaccessible states. Metadata-only content remains visibly limited. The evidence-intelligence API does not produce an overall verdict, and source independence remains unestablished; those constraints are carried into phase 6.


## Phase 6 implementation notes

The unified investigation endpoint supports four entry paths: search question, search claim, pasted text and pasted URL. Questions produce a cited plain-language answer from assessed evidence passages. Claims extracted from text or accessible links, and direct search claims, are researched and receive a structured verdict.

The verdict reasoner proposes one of the defined nuanced outcomes. A deterministic guardrail layer checks whether the evidence meets minimum requirements for that outcome: multiple distinct content groups, model-assessed primary-source role where required, contradictory/contextual evidence, and older/newer evidence for an outdated result. If safeguards fail, Qundar downgrades to insufficient evidence. These are conservative initial rules, not a calibrated truth score.

Question answers and claim reports only reference source IDs present in the evidence report. Unknown references are discarded. Each investigation is bounded to three claims, five sources per claim, fifteen total research sources and a 180-second request deadline. Source independence remains explicitly unestablished.


## Phase 7 implementation notes

The Next.js frontend is intentionally one-screen and task-focused: a single search/link input, an optional pasted-text fallback, one investigation action, and a structured evidence result. It presents question answers, claim verdicts, exact source passages, source metadata and limitations without introducing accounts, history, dashboards or social features.

The interface uses system/browser colours and plain product-name text only. The repository has no usable original Qundar logo, confirmed slogan or brand tokens; no replacement branding was created. Existing logo/favicon placeholders were left untouched. Original owner-provided assets and palette values must be reused verbatim when made available.


## Phase 8 implementation notes — integration, security and QA

The expensive API routers share a bounded in-memory sliding-window limiter: 10 requests per client peer per minute across expensive routes, with a stricter 5-per-minute bucket for complete investigations. A shared in-process semaphore caps expensive work at three concurrent requests. Request bodies are capped at 600 KB, and the API applies a 180-second investigation deadline plus claim/source budgets.

The initial limiter and semaphore are process-local. The backend container explicitly runs one Uvicorn worker; horizontal scaling requires a shared limiter or trusted edge controls. The application does not trust arbitrary forwarded client-IP headers.

The API adds request IDs, no-store response headers and baseline security headers. The frontend adds a Content Security Policy and browser security headers. CI runs Python and npm dependency audits, 109 backend tests, six Playwright browser tests and both container builds. Run #231 is the acceptance record.

No live provider smoke test, external penetration test or labelled real-world verdict calibration has been completed. Those remain launch blockers, not claims of completed verification.


## Phase 9 implementation notes — deployment preparation

The repository now includes a root Docker Compose stack for local integration, a root `.env.example`, a deployment guide, a production acceptance checklist and per-image `.dockerignore` files. Compose binds the web and API ports to loopback only; it is not a public TLS deployment. Both containers run as non-root, drop Linux capabilities, set no-new-privileges and have bounded PID counts.

The API exposes `/healthz` for liveness and `/readyz` for provider-configuration readiness. Readiness checks only for configured provider keys and a model name; it does not make external provider calls. The backend container explicitly uses one Uvicorn worker, matching the process-local rate limiter/semaphore design.

CI run #276 passed 109 backend tests and 9 subtests, Python and npm dependency audits, frontend type-check/build, six Playwright browser tests, both Docker image builds and `docker compose config --quiet`.

No cloud target was selected, no public deployment was performed, and no live provider credentials were available for smoke tests. Thus the code-side deployment phase is prepared, but production acceptance is not complete.

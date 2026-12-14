# Qundar — Project Case Study

**Project stage:** Early concept / repository scaffold  
**Category:** Information integrity, research tooling, browser productivity  
**Repository:** https://github.com/babzin/qundar  
**Last repository review:** 14 December 2026

## Overview

Qundar is an early-stage product concept for helping people examine online claims through evidence discovery and transparent source trails.

The idea is to make it easier to move from a claim to the material that supports, contradicts or contextualises it. Rather than treating an automated verdict as unquestionable truth, the intended experience centres on inspectable sources and clear evidence provenance.

## Problem being explored

Online claims are often repeated across multiple websites and social platforms. Readers may encounter similar wording without knowing whether those references are independent, whether they point to original evidence, or whether important context is missing.

Qundar explores a workflow that could help users:

- Research a claim across multiple sources.
- Compare supporting and contradicting material.
- Recognise repeated or closely related content.
- Inspect where evidence came from.
- Share a result with its source trail.

These are intended product capabilities, not features currently demonstrated by the repository.

## Product direction

The concept is organised around four areas:

1. **Claim research:** collect relevant reporting and references for a submitted claim.
2. **Evidence comparison:** organise material that supports, challenges or contextualises the claim.
3. **Source provenance:** make source identity and evidence references visible and inspectable.
4. **Browser workflow:** explore a browser extension as a convenient entry point for checking claims while browsing.

A future result page could communicate the assessment, evidence summary, source links, timestamps and limitations. Any automated assessment would need to communicate uncertainty rather than imply certainty.

## Technical direction under consideration

The repository's dependency declarations suggest a possible stack involving:

- **Backend:** Python, FastAPI and Pydantic.
- **Data layer:** SQLAlchemy, PostgreSQL-compatible async access and Alembic migrations.
- **Supporting services:** Redis and Celery for future background processing.
- **External integrations:** HTTP clients and source-discovery/scraping libraries.
- **Frontend:** a planned Next.js/TypeScript application.
- **Browser integration:** a planned Chrome extension.

This is a proposed direction inferred from the repository structure and dependency file. It is not a verified or operational architecture.

## Engineering considerations

The product would need to be designed around trust and safety from the beginning:

- Preserve source provenance so users can inspect the original material.
- Separate sourced facts, conflicting evidence and generated interpretation.
- Display uncertainty and explain why evidence may be incomplete.
- Protect URL retrieval against SSRF and unsafe redirects.
- Validate untrusted page content and avoid treating retrieved text as instructions.
- Enforce authentication and per-user authorization on the server.
- Protect credentials, limit abuse and define retention practices.

## Current implementation status

As of 14 December 2026, Qundar is not a runnable MVP.

A repository audit found 90 tracked files, of which 86 are zero bytes. The remaining non-empty files are the README, `.gitignore`, backend dependency declarations and a one-byte frontend page entry point.

The backend, frontend, verification logic, tests, browser extension and deployment configuration are placeholders. No application build, automated tests, endpoint behaviour, authentication flow or deployment has been verified.

The first repository maintenance change removed two empty tracked environment files and documented the scaffold's status. That cleanup did not implement product functionality.

## Next milestones

1. Define a small, testable first release scope.
2. Build a runnable application skeleton and establish CI.
3. Implement a single end-to-end claim research workflow with source provenance.
4. Add robust URL-fetch protections, validation and authorization.
5. Build the evidence and result interface.
6. Add automated tests for normal, ambiguous, malicious and unavailable-source cases.
7. Reassess whether a browser extension belongs in the first release or a later milestone.

## Honest portfolio summary

Qundar is an early-stage claim-verification product concept focused on multi-source evidence discovery and transparent source trails. I have documented its product direction, repository structure and implementation gaps, with an emphasis on evidence provenance, uncertainty and security requirements. The core application remains to be built.

---

**Accuracy note:** This case study describes the product concept and engineering direction. It does not claim that the planned features have been implemented or deployed.

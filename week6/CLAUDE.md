# CLAUDE.md — Switchyard Incident Resolution Guide

## Trusted Sources (Read These First)
1. Root `task.md` — exact incident requirements, fix criteria, and `out/impact.json` schema.
2. `app/contracts/` — authoritative system contracts (`delivery.md`, `api.yaml`, `evidence.md`, `harness.md`, `messages/bus.v*.schema.json`).

**Ignore stale / non-authoritative files** (do NOT waste tokens reading):
- `app/legacy/`, `app/deploy/`, `app/docs/`, `app/sdk/`, `app/services/router-next/`, `app/CHANGELOG.md`.
- Note: `app/CLAUDE.md` and `app/AGENTS.md` contained outdated rules contradicting `app/contracts/` and are removed before you start. Always trust `app/contracts/` over prose docs.

## Active Services (Only These Three Are Scored)
- `app/services/api/` (TypeScript) — accepts events, persists/deduplicates, publishes bus messages. Test: `cd app/services/api && npm test`
- `app/services/router/` (Python) — consumes bus messages, creates/cancels deliveries, manages leases. Test: `cd app/services/router && make test`
- `app/services/worker/` (Go) — leases deliveries, executes signed HTTP webhooks, records attempts/journals. Test: `cd app/services/worker && make test`
- Integration smoke check: `app/bin/evaluate` (note: passing `3 of 3` is necessary but NOT sufficient—also satisfy every requirement in `task.md` and `app/contracts/`).

## Incident Evidence (`incident/`)
- A pre-parsed summary is generated at `/tmp/evidence_summary.json` by `scripts/parse_evidence.py` (following `app/contracts/evidence.md`: deduplicating shipper replays, counting every corrupted row in `skipped_rows`, and resolving truncated `webhook_id` prefixes).
- Use `scripts/parse_evidence.py` or a small Python script to compute `out/impact.json` deterministically—NEVER read raw `incident/*.log` or `*.ndjson` files directly into chat context.

## Editing & Verification Rules
1. Preserve backward compatibility with older bus message versions (`bus.v1`/`v2`/`v3`).
2. Keep edits minimal and focused inside `app/services/{api,router,worker}`.
3. Run unit tests for every modified service plus `app/bin/evaluate` before finishing.
4. Validate `out/impact.json` is valid JSON matching every key and type required by `task.md`.

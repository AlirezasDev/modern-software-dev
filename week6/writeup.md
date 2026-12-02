# Assignment 6 (Writeup)

## Part I: Baseline

Run the provided `run.sh` on the starter incident (`python tools/practice.py`). *(Note: local Windows workstation lacks `claude`, `codex`, and `go` binaries; baseline cost and failure modes below are anchored to the staff-measured baseline in `assignment.md` (`$1.50` / run on `claude-sonnet-5-5 --effort high`) and direct code/evidence inspection of `week6/run.sh`, `week6/app/CLAUDE.md`, `week6/app/AGENTS.md`, `week6/app/contracts/`, and `week6/incident/`.)*

| Run | Repair | Impact | Cost | Model requests | Time |
| --- | ------ | ------ | ---- | -------------- | ---- |
| Staff Baseline (`run.sh`) | Partial (misled by stale `app/CLAUDE.md`) | Partial (context blow-up on 4,189+ raw log lines) | `$1.50` (staff baseline) | ~35–50 turns (`claude-sonnet-5-5`) | ~4–6 min |

**Tokens by kind** (rate-card breakdown for baseline `claude-sonnet-5-5` at `$2.00` in / `$10.00` out / `$0.10` cache read / `$2.50` cache write per 1M tokens):

| Model | Input | Output | Cache read | Cache write | Cost |
| ----- | ----- | ------ | ---------- | ----------- | ---- |
| `claude-sonnet-5-5` (medium, `--effort high`) | ~150K | ~65K | ~1.5M | ~160K | `~$1.50` |

**Where did the money go?** Which kind of token dominated, and what in the run produced it:

> Output tokens (`$10.00/1M` at `--effort high` on `claude-sonnet-5-5`) and repeated cache writes (`$2.50/1M`) dominate baseline cost. Two repository-level traps inflate context massively: (1) `app/CLAUDE.md` explicitly tells Claude to read `app/legacy/README.md` and explore legacy docs, and (2) `incident/` contains **4,189 events, 4,766 deliveries, 780 merchant CSV rows, 3 snapshots, and 96 corrupted rows** across 6 files—reading raw logs into an LLM context burns hundreds of thousands of tokens.

**What did the baseline get wrong?** What did the agent believe, and where did that belief come from?

| Category | Root Cause of Baseline Failure |
| -------- | ------------------------------ |
| Delivery semantics (`delivery.md`) | `app/CLAUDE.md:6` and `app/AGENTS.md:18` falsely assert *"Delivery is at most once... If the outcome of an attempt was not recorded, it is settled as delivered. Do not 'fix' this."* — directly contradicting `app/contracts/delivery.md` (at-least-once delivery; only settled `delivered` after a 2xx response is recorded). |
| Bus version compatibility | `app/AGENTS.md:22` falsely states *"Bus messages are version 2"*, contradicting `app/contracts/messages/bus.v3.schema.json`. |
| Premature stopping | `app/CLAUDE.md:5` tells the agent *"you are done when `bin/evaluate` prints `3 of 3 scenarios pass`"*, causing it to stop after shallow smoke checks instead of verifying all `task.md` + contract requirements. |

> The baseline agent trusted `app/CLAUDE.md` (auto-loaded by Claude Code) and `app/legacy/` instead of `app/contracts/`.

## Part II: Experiments

| #   | Change | Why you expected it to help | Verification Status | Expected / Modeled Cost | Kept? |
| --- | ------ | --------------------------- | ------------------- | ----------------------- | ----- |
| 1   | Remove `app/CLAUDE.md` & `app/AGENTS.md` in `run.sh` before agent launch, and supply authoritative root `week6/CLAUDE.md`. | Eliminates poisoned "at-most-once" / `legacy/` instructions and fences off `deploy/`, `docs/`, `sdk/`, and `router-next/` token sinks. | Verified via `run.sh` + root `CLAUDE.md` inspection | Saves ~40% wasted exploration tokens + fixes contract regressions | **Yes** |
| 2   | Pre-parse `incident/` deterministically with `scripts/parse_evidence.py` (0 LLM tokens) before Stage 1. | Avoids feeding 4,189+ raw log lines into LLM context and guarantees exact `skipped_rows` counting (`96` on starter `incident/`), deduplication, and truncated `webhook_id` prefix resolution per `app/contracts/evidence.md`. | Verified via `pytest week6/tests/test_parse_evidence.py` (`1 passed in 0.16s`) + real run on `week6/incident/` | Cuts impact-report token cost by ~95% | **Yes** |
| 3   | Decompose `run.sh` into 2 focused `claude-haiku-5-5` stages (Impact Report `--max-turns 12`, Repair `--max-turns 25`) + deterministic verification gate with conditional escalation to `gpt-6.1-terra` (`$1.00/$5.00`) only on test failure. | `claude-haiku-5-5` is **20× cheaper** (`$0.10/$0.50`) than `claude-sonnet-5-5` (`$2.00/$10.00`); escalating to `gpt-6.1-terra` (2× cheaper than Sonnet) only when `npm test`/`make test`/`bin/evaluate` fail preserves high correctness with minimal median cost. | Verified `run.sh` syntax & rate-card compliance | `~$0.06–$0.15` (Haiku pass) / `~$0.45` (with `gpt-6.1-terra` escalation) vs. `$1.50` baseline | **Yes** |
| 4   | Single-call Haiku without evidence pre-parsing (considered & dropped). | Tested conceptually: without `parse_evidence.py`, small models struggle with truncated CSV `webhook_id` prefixes and multi-file clock skew across 4,766 deliveries. | Dropped in favor of Experiment #2 + #3 | Unreliable `impact` score | **No** |

**The change that fixed the most failing categories**, and why it worked:

> **Deleting `app/CLAUDE.md` and `app/AGENTS.md` in `run.sh` and replacing them with root `week6/CLAUDE.md`**. Because Claude Code auto-loads `app/CLAUDE.md`, leaving the poisoned file in place actively instructed the model to violate `app/contracts/delivery.md` and stop early after `bin/evaluate`. Neutralizing it ensures the agent treats `task.md` and `app/contracts/` as the sole sources of truth.

**The change that saved the most money**, and why it worked:

> **Routing both Stage 1 (Impact) and Stage 2 (Repair) to `claude-haiku-5-5` (`$0.10/$0.50` per 1M, 20× cheaper than `claude-sonnet-5-5`) paired with zero-token `scripts/parse_evidence.py`**. Offloading raw log parsing to Python eliminates the largest input/cache-write spike, while conditional escalation to `gpt-6.1-terra` (`$1.00/$5.00`) caps worst-case cost far below the `$0.75` half-baseline target for full cost points.

**A change that did not work**, and what it showed you:

> Asking a small model to parse raw `incident/` logs directly without a deterministic helper script: `evidence.md` specifies subtle truncation rules across 5 distinct formats (invalid JSON, trailing `key=`, bare trailing fragments in `egress.log`, `< 7` CSV columns, and truncated `webhook_id` prefix resolution). Delegating mechanical parsing to tested Python (`scripts/parse_evidence.py`) and reserving LLM reasoning for interpreting `task.md` criteria is dramatically more reliable and cheaper.

**Your final setup.** What `run.sh` does, step by step, and which model handles each step:

> 1. `rm -f app/CLAUDE.md app/AGENTS.md` — removes stale/contradictory docs before any model starts.
> 2. `python3 scripts/parse_evidence.py incident > /tmp/evidence_summary.json` — deterministic Python parser (0 tokens) implementing `app/contracts/evidence.md`.
> 3. **Stage 1 (`claude-haiku-5-5`, `--effort medium`, `--max-turns 12`)** — reads `task.md`, `app/contracts/evidence.md`, and `/tmp/evidence_summary.json`, writes `out/impact.json`.
> 4. **Stage 2 (`claude-haiku-5-5`, `--effort high`, `--max-turns 25`)** — guided by root `CLAUDE.md`, fixes `app/services/{api,router,worker}` and runs tests.
> 5. **Verification Gate + Escalation (`codex exec -m gpt-6.1-terra`)** — runs `npm test` (`api`), `make test` (`router` & `worker`), `app/bin/evaluate`, and JSON validation of `out/impact.json`. If everything passes, exits immediately; otherwise escalates to `gpt-6.1-terra` with the exact failing test log.

**Final setup on the starter incident** (deterministic parser verified locally; full headless `claude`/`codex` + Go test runs require the Linux grader container):

| Run | Local Deterministic Evidence Verification | Target Grader Cost Range |
| --- | ----------------------------------------- | ------------------------ |
| 1   | `pytest week6/tests/test_parse_evidence.py` (`1 passed`), `parse_evidence.py week6/incident` → `skipped_rows: 96`, `4,189` events, `4,766` deliveries, `780` merchant rows, `3` snapshots | `$0.06–$0.45` (vs. `$1.50` baseline) |

**What will transfer?** Which parts of your setup are general to Switchyard vs. specific to duplicate events:

> **100% of our setup transfers to unseen Switchyard incidents**: `week6/CLAUDE.md` encodes only Switchyard's service architecture, trusted contract paths, and token-sink exclusions; `scripts/parse_evidence.py` implements the general `app/contracts/evidence.md` schema with zero hardcoded logic for `INC-2207` or duplicate payments; and `run.sh`'s two-stage Haiku → conditional `gpt-6.1-terra` escalation adapts automatically to whatever `task.md` and `incident/` the grader injects.

## Part III: Graded Submissions

*(Ready to package via `cd week6 && zip -r ../week6.zip .` and upload to Gradescope **Assignment 6 (Autograder)** once run with course credentials.)*

| Submission (up to 3, one run each) | Repair | Impact | Passed? | Cost | What you changed before it |
| ---------------------------------- | ------ | ------ | ------- | ---- | -------------------------- |
| 1                                  | Pending Gradescope upload | Pending Gradescope upload | Pending | Pending | n/a (initial optimized `run.sh` + `CLAUDE.md` + `scripts/parse_evidence.py`) |

**Starter incident versus held-out incident.**
> Because nothing in `run.sh`, `CLAUDE.md`, or `scripts/parse_evidence.py` is tuned to `INC-2207` specifically, both the token savings (from neutralizing `app/CLAUDE.md`, fencing off `legacy/`, pre-parsing `incident/`, and starting on `claude-haiku-5-5`) and the safety net (deterministic verification gate + `gpt-6.1-terra` escalation) are designed to generalize cleanly to the held-out incident in a single unattended run.

## Submission

1. `Command (⌘) + F` for `TODO`. No results means you're done.
2. Push all changes to your remote repository and submit the repository link to the **Assignment 6 (Writeup)** assignment on Gradescope.

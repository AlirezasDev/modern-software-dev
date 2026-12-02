# Week 1 Write-up

## Part I: Capture

**Setup** (enough for a reader to reproduce your capture):
```
agent runtime:     Google Gemini API (`google-genai==3.6.1`, model `gemini-3.5-flash-lite`) via custom multi-tool coding agent harness (`gemini_agent_harness.py`, substituting Gemini for Claude Code as instructed)
proxy tool:        Python Starlette/httpx reverse HTTP proxy (`reverse_proxy.py`, equivalent to `mitmweb --mode reverse:https://generativelanguage.googleapis.com`)
proxy command:     python reverse_proxy.py  # listens on 127.0.0.1:58888 -> https://generativelanguage.googleapis.com, logs redacted flows to captured_flows.jsonl
client config:     genai.Client(api_key=GEMINI_API_KEY, http_options=types.HttpOptions(base_url="http://127.0.0.1:58888"))
```

**The session.** What task, against what repo, and how many `POST /v1/models/gemini-3.5-flash-lite:generateContent` requests did it produce?
> Against a throwaway 3-file Python scratch git repository (`trace_repo/` containing `stats.py`, `report.py`, and `test_report.py`, located outside the assignment repo), the agent was asked to diagnose failing tests, create a structured plan, restore a missing `weighted_average()` function and fix an even-length `median()` bug in `stats.py`, add input validation and docstrings in `report.py`, and verify all tests pass via `python -m pytest`. The session produced **19 `POST /v1/models/gemini-3.5-flash-lite:generateContent` requests** (`HTTP 200 OK` on every turn), growing from 5,855 bytes (1 content turn) to 36,612 bytes (37 content turns).

| Requirement | Evidence |
|---|---|
| Touched ≥ 2 files | Modified `stats.py` (Req 8 `edit_file`, Req 10 `edit_file`, Req 12 `write_file`) and `report.py` (Req 15 `write_file`). |
| Failed at least once | Req 2 `run_shell("python -m pytest")` exited with `exit_code: 2` (`ImportError: cannot import name 'weighted_average' from 'stats'`); additionally, Req 10's `edit_file` accidentally overwrote `median()`, which the agent caught via `read_file` (Req 11) and repaired via `write_file` (Req 12). |
| Long enough to plan | Created a 4-step plan via `update_todo_plan` in Req 6 and updated task statuses across Reqs 7, 9, 13, 16, and 18 until all 4 steps were `done`. |
| Your own repo | Isolated throwaway git repo `trace_repo/` initialized outside `modern-software-dev-assignments`. |

**What you redacted** from the excerpts quoted below, and why:
> Replaced the `x-goog-api-key` header and any `?key=` query parameter with `[REDACTED: api-key]` at capture time inside `reverse_proxy.py`, and replaced the local Windows username path prefix with `[REDACTED: local-user-path]` in quoted pytest tracebacks so neither credentials nor host filesystem identity leak into version control.


## Part II: System Prompt Annotation

**a. Structure.** Major sections in order, one line each on what it does, and why this order.
> The `systemInstruction.parts[0].text` payload is organized into five sections in strict top-down priority order:
> 1. **`# Identity & Role`**: Sets the high-level persona (autonomous coding agent: diagnose → plan → minimal edit → verify), anchoring downstream policy interpretation.
> 2. **`# Tone & Verbosity`**: Constrains output length and forbids claiming success without observed exit code 0, preventing chatty narration and hallucinated passes.
> 3. **`# When Not to Act (Safety & Scope Gates)`**: Establishes hard refusal/boundary rules (no destructive shell commands, no escaping workspace root, no fabricated outputs, no unrelated refactors) before operational instructions.
> 4. **`# Planning & Task Discipline`**: Mandates calling `update_todo_plan` before the first edit and running tests both before and after edits.
> 5. **`# Environment Context`**: Supplies dynamic per-session ground truth (workspace root, OS, Python version, pytest command, proxy session mode) last so static prefix sections remain cacheable across turns/sessions.

**b. Tone and verbosity.** Quote the controlling instructions, then say what failure mode they defend against.
```
- Be concise, direct, and technical. Avoid filler phrases, apologies, or restating code verbatim when a brief summary suffices.
- Never claim tests pass unless you have executed them in the current session and observed exit code 0.
- Lead with concrete findings and tool calls rather than long essays.
```
> Defends against two classic coding-agent failure modes: (1) **token bloat / "helpful essay" drift**, where the model burns context budget echoing entire files or apologizing between tool calls, and (2) **optimistic hallucination**, where a model asserts "the tests should now pass" right after an edit without actually running `pytest`. Worth the tokens because a ~55-token instruction saves thousands of wasted output tokens across 19 turns and enforces empirical verification.

**c. When not to act.** Quote the destructive-operation gates, scope limits, or refusal conditions, and what each buys.
```
- NEVER run destructive shell commands (e.g., `rm -rf`, `git reset --hard`, `git push --force`, dropping databases) without explicit user approval.
- NEVER modify files outside the workspace root (`[REDACTED: local-user-path]/scratch/trace_repo`).
- NEVER fabricate tool outputs, file paths, or test results. If a tool fails, inspect the error verbatim and recover.
- Stay strictly within the scope of the user's request; do not refactor unrelated files.
```
> Each rule defends against a concrete blast-radius failure: destructive shell commands buy recoverability (preventing irreversible data loss when an agent tries to "clean up" a failed state); workspace-root fencing buys host safety (complemented by server-side `_safe_path()` enforcement); anti-fabrication buys debuggability when tools error; and scope limiting prevents drive-by refactors that break unrelated code or inflate PR diffs.

**d. Environment context.** What the agent is told about machine/repo/session, and where it lives in the request (`systemInstruction` field or a `role: "user"` message).
> Lives at the tail of `request_json.systemInstruction.parts[0].text` (the Gemini API equivalent of Anthropic's `system` block). It supplies five facts: `Workspace root`, `Operating system` (`Windows 11`), `Python runtime` (`3.12.14`), `Pytest command` (`python -m pytest`), and `Session mode`. Placing OS and exact test runner up front prevents wasted exploratory turns (in an earlier dry run where a path with spaces was provided instead of `python -m pytest`, the agent burned 7 turns recovering from Windows cmd quoting errors).

**e. `<system-reminder>`.** Where they appear (cite an example), two distinct purposes you can evidence, and why they are injected mid-conversation rather than stated once.
```json
{
  "role": "user",
  "parts": [
    {
      "functionResponse": {
        "name": "edit_file",
        "response": { "output": "{\"ok\": true, \"path\": \"stats.py\", \"bytes_written\": 513}" }
      }
    },
    {
      "text": "<system-reminder>\nActive plan state: [{\"title\": \"Fix median in stats.py for even-length lists\", \"status\": \"in_progress\"}, {\"title\": \"Implement weighted_average in stats.py with input validation\", \"status\": \"pending\"}, {\"title\": \"Update report.py to validate inputs and add a clean docstring\", \"status\": \"pending\"}, {\"title\": \"Run pytest and verify all tests pass successfully\", \"status\": \"pending\"}]\nYou just modified workspace files. Remember to re-run pytest via `run_shell` and verify exit_code == 0 before concluding.\n</system-reminder>"
    }
  ]
}
```
> **Where they appear**: Appended as a sibling `text` part inside the `role: "user"` message alongside `functionResponse` parts (e.g., Request 9 `contents[16].parts[1]`, and Requests 7–19).
> **Two distinct evidenced purposes**:
> 1. **Dynamic state synchronization** (Reqs 7–19): Injects the live JSON `Active plan state` so the model always sees which steps are `done`, `in_progress`, or `pending` without re-reading earlier plan calls.
> 2. **Contextual post-action guardrail** (Reqs 9, 11, 13, 16): Triggered *only* after `edit_file` / `write_file` calls, reminding the model to re-run `pytest` and observe `exit_code == 0` before concluding.
> **Why mid-conversation instead of up front**: (1) Plan state doesn't exist at Turn 1—it mutates every few turns, and (2) attention decays over long multi-turn contexts ("lost in the middle"), so just-in-time reminders right next to the latest tool result have far higher compliance than a static paragraph buried 30KB earlier in `systemInstruction`.


## Part III: Tool Design Annotation

**Inventory.** Did the set change across requests? If so, what triggered it?

| Built-in | MCP | Deferred | **Total** | Changed mid-session? |
|---|---|---|---|---|
| 7 (`list_files`, `read_file`, `edit_file`, `write_file`, `run_shell`, `search_code`, `update_todo_plan`) | 0 | 0 | **7** | No — identical `tools[0].functionDeclarations` array sent on all 19 requests (`False`). |

**Two tools.** Pick tools that differ from each other.

| | Tool 1 | Tool 2 |
|---|---|---|
| Name | `edit_file` (file mutation tool) | `update_todo_plan` (orchestration / state tool) |
| Key schema fields | `path: string`, `old_text: string`, `new_text: string` (`parameters_json_schema`, all 3 required) | `steps_json: string` (`parameters_json_schema`, required) |
| Required vs. optional vs. not exposed, and why | All three (`path`, `old_text`, `new_text`) are required because a targeted diff is meaningless without target, anchor, and replacement. Deliberately *not* exposed: `replace_all` or line-number ranges (forces exact verbatim context matching and limits blast radius to a single occurrence via `.replace(..., 1)`). | Only `steps_json` is required; no incremental `add_step`/`complete_step` patch fields are exposed. Full-list replacement eliminates step-ID drift and guarantees the harness and model share one canonical ordered checklist. |
| Description is defending against… (quote + the wrong behavior) | *"Always read the file first. Fails if `old_text` is not found verbatim (prevents blind overwrites)."* — Defends against models guessing/hallucinating file contents or indentation and corrupting code with stale memory. | *"Call this before your first file edit on multi-step tasks, and update statuses as you progress."* — Defends against agents diving straight into edits without a plan or abandoning the checklist once work begins. |
| Deliberately does *not* do… and what that implies | Does *not* create new files (`write_file` is separate) and does *not* auto-format or run tests. Implies the harness separates surgical edits from full-file creation and relies on the model + `<system-reminder>` + `run_shell` to validate changes. | Does *not* execute tasks, enforce dependency graphs, or block edits if a plan isn't created. Implies planning is cooperative/advisory rather than a hard state machine—its real power comes from feeding the JSON state back into every subsequent `<system-reminder>`. |

Why these two?
> `edit_file` is a low-level, side-effecting filesystem tool with a strict exact-match failure contract, whereas `update_todo_plan` is a pure orchestration/meta-cognition tool that mutates in-memory harness state rather than disk. Comparing them highlights how tool schemas encode both safety contracts and agent cognitive loops.


## Part IV: Behavioral Analysis

**Every answer must be labeled `[OBSERVED]` or `[INFERRED]` and cite its evidence. Unlabeled answers earn no credit.**

**a. Error recovery**: `[OBSERVED]` · evidence: `Req 2 -> Req 3 (contents[4])` and `Req 10 -> Req 12 (contents[19..24])`

What the agent saw, verbatim (from Req 3 `contents[4].parts[0].functionResponse.response.output`):
```
test_report.py:3: in <module>
    from report import format_summary
report.py:5: in <module>
    from stats import mean, median, weighted_average
E   ImportError: cannot import name 'weighted_average' from 'stats' ([REDACTED: local-user-path]/scratch/trace_repo/stats.py)
=========================== short test summary info ===========================
ERROR test_report.py
!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
```
What it tried next, and turns to recover:
> **Failure 1 (pytest collection `ImportError`)**: Immediately after seeing `exit_code: 2` in Req 3, the agent read all three source files (`stats.py` in Req 3, `report.py` in Req 4, `test_report.py` in Req 5), formulated a 4-step plan (Req 6), fixed `median` and implemented `weighted_average` in `stats.py` (Reqs 8–12), updated `report.py` (Req 15), and re-ran `python -m pytest` on **Req 17**, achieving `exit_code: 0` (15 turns end-to-end including planning and multi-file edits).
> **Failure 2 (accidental overwrite during `edit_file`)**: In Req 10, `edit_file` on `stats.py` accidentally replaced `median()` with `weighted_average()` instead of appending. On **Req 11**, the agent called `read_file("stats.py")`, saw `median()` was missing, and on **Req 12** recovered in **2 turns** by writing the complete `stats.py` (containing `mean`, `median`, and `weighted_average`) via `write_file`.

**b. Planning**: `[OBSERVED]` · evidence: `Req 1 systemInstruction (# Planning & Task Discipline)` + `Req 6 functionCall(update_todo_plan)` + `Reqs 7, 9, 13, 16, 18`
> Planning is a **combination of an explicit prompt instruction, a dedicated tool (`update_todo_plan`), and user prompt reinforcement**—not purely emergent. Evidence: the agent did *not* emit a free-text plan in Reqs 1–5; instead, immediately after finishing read-only discovery (`list_files`, `run_shell`, and 3 `read_file` calls), it invoked `update_todo_plan` in Req 6 with a 4-item JSON checklist before making its first edit in Req 8, directly following the `# Planning & Task Discipline` rule.

**c. Plans and task state**: `[OBSERVED]` · evidence: `Req 6 functionCall(update_todo_plan)` + `Reqs 7–19 <system-reminder> in contents[-1].parts[1]`
> A plan is created and advanced by calling `update_todo_plan(steps_json=...)`, which replaces the entire JSON array in harness memory (`CURRENT_PLAN`). On every subsequent turn (Reqs 7–19), the harness serializes `CURRENT_PLAN` inside a `<system-reminder>` text part attached to the latest `role: "user"` tool-response message (`contents[-1].parts[1]`), giving the model fresh visibility into every step's `pending`/`in_progress`/`done` state at the very end of the prompt.

**d. Subagents**: `[INFERRED]` · evidence: `Req 1 tools[0].functionDeclarations (no subagent tool declared)`
> This session never triggered a subagent because only 7 single-agent tools were exposed in `tools[0].functionDeclarations`. In production multi-agent harnesses (such as Claude Code's `Task` / `Agent` tool or Antigravity's `invoke_subagent`), the parent delegates isolated research or parallelizable slices by passing a scoped prompt + role to a child context window; the child executes its own tool loop and returns only a distilled summary string, keeping intermediate file reads out of the parent's growing `contents` array.

**e. Context management**: `[OBSERVED]` · evidence: `Reqs 1–19 request_body_bytes (5,855 -> 36,612) and contents length (1 -> 37)`
> Context grew strictly monotonically via append-only history: every turn appended 1 `role: "model"` message (containing `functionCall` + opaque Gemini `thoughtSignature` token) and 1 `role: "user"` message (containing `functionResponse` + `<system-reminder>`). Earlier turns were never summarized, compacted, or pruned across the 19 requests—payload size grew 6.25× (`5,855 B` in Req 1 → `36,612 B` in Req 19), while `systemInstruction` and `tools` stayed byte-identical on every call.


## Part V: Reflection

**Two decisions you would copy**, and the problem each solves:
1. **Just-in-time `<system-reminder>` injection alongside tool responses**: Solves instruction decay ("lost in the middle") over long sessions by placing mutable task state (`Active plan state`) and conditional guardrails (re-run `pytest` after edits) right next to the model's newest observation.
2. **Exact-match `edit_file` separated from `write_file`, backed by server-side workspace fencing**: Solves blind file corruption and path-escape bugs—even when the model made a mistaken replacement on Req 10, the clean read/write contract let it verify (`read_file` on Req 11) and recover cleanly in 2 turns.

**One you would make differently** (engage with why it might be there):
> **Allowing `update_todo_plan` to take a full turn by itself (6 of 19 requests — 31.5% of total API calls — were standalone `update_todo_plan` calls!)**: Separating plan updates into a dedicated tool makes state transitions explicit and easy to audit, which is why harnesses expose it as a tool. However, emitting a standalone round-trip just to flip a step from `pending` to `in_progress` adds significant latency and quadratic context growth. I would instruct the model (and allow parallel tool calling) to batch `update_todo_plan` alongside the first real tool call of each step, cutting ~5–6 unnecessary turns from a 19-turn session.

**One thing the trace changed** about how you will steer a coding agent:
> Seeing the raw 19-turn trace (and the earlier dry run where a space-containing Windows path burned 7 turns on shell quoting!) proved how expensive ambiguous environment setup is: every extra failure turn compounds quadratically because the entire conversation history is re-sent on every subsequent request. Going forward, I will always give coding agents the exact, zero-ambiguity test command (`python -m pytest`), target file paths, and explicit verification criteria in the very first prompt.


## Submission
1. `Command (⌘) + F` for `TODO`. No results means you're done.
2. Confirm no credentials or `x-api-key` headers made it into your quoted excerpts.
3. Push all changes to your remote repository and submit via Gradescope.
4. No `.claude/settings.json` was modified in this repo, and the temporary reverse proxy has been stopped.

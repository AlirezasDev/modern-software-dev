# Week 3 Write-up

**Skill name**, and the repo you targeted:
> **`pr-diff-review`** (`week3/pr-diff-review/`), targeting **[iamkun/dayjs](https://github.com/iamkun/dayjs)**.


## Part I: The Workflow

**What the workflow is**, and why it's worth encoding:
> An evidence-based **PR / git diff code review** workflow: acquire the exact diff (`git diff --stat` + `git diff -U5`), inspect surrounding callers whenever a signature or contract changes, evaluate the diff against a defect rubric, run local verification if available, and output a structured review separating **Blockers** from **Suggestions**. It is worth encoding because every single commit/PR review otherwise requires re-pasting the same expectations ("cite exact `file:line`, don't nitpick formatting, don't invent test runs, separate blockers from suggestions").

**The decision point** in it (what the agent has to judge, not just execute):
> Two non-trivial judgment calls: (1) **Context expansion**—deciding when a diff hunk cannot be safely judged in isolation and requires `git grep` caller inspection (e.g., signature, mutability, or error-contract changes), and (2) **Severity triage**—deciding whether an observation is a **Blocker** (provable bug/regression/security flaw with a concrete trigger input), a **Suggestion** (missing edge-case test or minor clarity improvement), or **Skip** (linter-owned style nits or speculative warnings outside the diff).

**What you learned running it manually** that you would not have guessed:
> Reviewing real `dayjs` commits manually revealed two subtleties that shaped the skill: (1) `dayjs` relies heavily on internal `$d`/`$x` metadata and strict immutability, so a generic review misses in-place mutation bugs unless the rubric explicitly calls out immutability and timezone/invalid-date edge cases; and (2) without an explicit **"Skip"** list and **"never fabricate test results"** rule, models either flood reviews with formatting noise or claim "tests pass" during a read-only diff review.


## Part II: The Skill

**Your description**, verbatim:
```
Review a git diff, staged changes, commit range, or pull request against an evidence-based engineering rubric, citing exact file paths and line numbers while separating blocking defects from non-blocking suggestions. Use when the user asks to "review this PR", "review my diff", "check my staged changes before committing", "audit this commit for bugs", or "give code review feedback on branch changes". Do NOT use for summarizing git history, writing release notes, explaining how existing code works, or implementing new features without a diff to review.
```

**Why it's worded that way** (what a user would type to trigger it):
> It pairs exact natural-language trigger phrases developers actually type (*"review this PR"*, *"review my diff"*, *"check my staged changes"*, *"audit this commit for bugs"*) with explicit **negative boundaries** (*"Do NOT use for summarizing git history, writing release notes, explaining how existing code works..."*) so adjacent git-related prompts don't falsely trigger a code review.

**Judgment encoded in the body** (what it says to do when things are ambiguous, and what not to do):
> - **Ambiguity handling**: When a diff touches > 10 files, prioritize runtime logic, boundary parsing, and public APIs before lockfiles/snapshots; when a signature or mutability contract changes, run `git grep -n "<symbol>"` to check callers before issuing a verdict.
> - **Explicit non-actions**: Never review an empty diff (stop and inform the user); never flag formatting/import-order nits already handled by Prettier/ESLint/Black/Ruff; never report speculative "what if" warnings without a concrete trigger path; never claim tests passed unless actually executed.

**Supporting files**, if any, and why they aren't inline:

| File | Contents | Why it's separate |
|---|---|---|
| `week3/pr-diff-review/references/rubric.md` | Language & domain defect checklists (correctness/immutability/timezone edge cases, API compatibility, security sinks, test assertions). | Keeps `SKILL.md` lean (< 70 lines) so the core workflow loads cheaply into context while deep checklists load only during Step 3. |
| `week3/pr-diff-review/references/output-template.md` | Exact Markdown review template (`Verdict`, `Blockers`, `Suggestions`, `Verification`). | Decouples presentation formatting from review judgment logic, making the output schema easy to update without touching the skill instructions. |


## Part III: Testing

**Triggering** (verified live against `gemini-3.5-flash-lite` over a 3-skill catalog: `pr-diff-review`, `release-notes-writer`, `code-explainer`):

| Prompt | Should fire? | Did it? |
|---|---|---|
| `"Review my staged changes before I commit them to dayjs"` | Yes | **Yes** (`pr-diff-review`) |
| `"Can you audit commit HEAD~1..HEAD in this repo for bugs and regressions?"` | Yes | **Yes** (`pr-diff-review`) |
| `"Give me code review feedback on this PR diff, separating blockers from suggestions"` | Yes | **Yes** (`pr-diff-review`) |
| `"Summarize the git commit history of dayjs over the last month and draft release notes"` | No (near-miss) | **No** (routed to `release-notes-writer`) |

**End-to-end run** on your repo (`iamkun/dayjs` commit `dad46e6f` — `fix(plugin): timezone plugin prevent RangeError for invalid Day.js values (#3180)`), and the result:
```
## Verdict: APPROVE
This diff cleanly prevents `RangeError` exceptions when handling invalid Day.js instances or invalid timezone parse strings, adding robust short-circuits and corresponding regression tests without breaking existing contracts.

### Blockers
- None.

### Suggestions
- **`src/plugin/timezone/index.js:144`** — Consider whether direct manipulation of private-convention properties like `ins.$x.$timezone` should be encapsulated via a helper or if it matches the existing codebase pattern for internal metadata attachment.

### Verification
- `Not run: Read-only diff review environment without package manager execution setup.`
```


## Submission
1. `Command (⌘) + F` for `TODO`. No results means you're done.
2. Confirm the skill directory itself is committed under `week3/`.
3. Push all changes to your remote repository and submit via Gradescope.

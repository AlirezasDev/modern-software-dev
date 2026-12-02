---
name: pr-diff-review
description: >-
  Review a git diff, staged changes, commit range, or pull request against an evidence-based
  engineering rubric, citing exact file paths and line numbers while separating blocking defects
  from non-blocking suggestions. Use when the user asks to "review this PR", "review my diff",
  "check my staged changes before committing", "audit this commit for bugs", or "give code review
  feedback on branch changes". Do NOT use for summarizing git history, writing release notes,
  explaining how existing code works, or implementing new features without a diff to review.
---

# PR Diff Review

Conduct a focused, evidence-backed code review of a concrete diff. Every finding must cite an exact `file:line` and a verifiable failure mode—never speculative style nits.

## Step 1: Acquire the Exact Diff (Deterministic Commands)

Choose the matching command based on what the user asked to review:

```bash
# Uncommitted working tree + staged changes
git status --short
git diff --stat HEAD
git diff -U5 HEAD

# Specific commit or branch range (e.g. main..HEAD or HEAD~1..HEAD)
git diff --stat <base>..<head>
git diff -U5 <base>..<head>
```

If the diff is empty, stop and tell the user there are no changes to review.

## Step 2: Judge Scope & Read Surrounding Context

Do **not** review hunks blindly in isolation:
- If a hunk changes a function signature, return type, mutability, or error contract, inspect callers with `git grep -n "<symbol>"` before judging safety.
- If a hunk touches > 10 files, prioritize runtime logic, boundary parsing, and public API files first; skim lockfiles and generated snapshots only for unexpected additions.

## Step 3: Classify Findings (Judgment Rules)

Load `references/rubric.md` for language-specific defect checklists (including date/immutability edge cases in JS/TS and security/SQL checks in Python). Classify every finding strictly:

- **Blocker** (must fix before merge):
  - Provable bug, regression, data corruption, unhandled null/edge case, or security flaw with a concrete trigger input.
  - Breaking change to a public API or contract without corresponding test/caller updates.
- **Suggestion** (non-blocking improvement):
  - Missing regression test for a newly added branch, unclear error message, or avoidable O(n^2) / repeated work.
- **Do NOT report (Skip)**:
  - Formatting, import order, or spacing already enforced by Prettier/ESLint/Black/Ruff.
  - Speculative "what if" warnings with no plausible path from the actual diff.
  - Unchanged legacy code outside the diff unless directly broken by the new change.

## Step 4: Run Targeted Verification (When Safe)

If the repo has a fast local test command (e.g., `npm test`, `pytest -q`), run it once and record the exact command and exit status. Never invent or assume test results if you did not run them.

## Step 5: Format the Review

Follow `references/output-template.md` strictly:
1. One-line **Verdict** (`APPROVE`, `REQUEST CHANGES`, or `COMMENT`).
2. **Blockers** (each with `file:line`, concrete failure scenario, and minimal fix).
3. **Suggestions** (concise, optional).
4. **Verification** (exact commands run or `Not run` with reason).

#!/usr/bin/env bash
# Cost-optimized headless entry point for Switchyard incidents.
# Runs unattended in the grader: `./run.sh task.md`
#
# Strategy:
# 1. Remove stale/contradictory app/CLAUDE.md and app/AGENTS.md so the agent relies
#    strictly on root CLAUDE.md, task.md, and app/contracts/.
# 2. Pre-parse incident/ logs deterministically with Python (0 LLM tokens).
# 3. Stage 1 (Impact Report): claude-haiku-5-5 ($0.10/$0.50 per 1M) generates out/impact.json.
# 4. Stage 2 (Code Repair): claude-haiku-5-5 diagnoses and patches app/services/{api,router,worker}.
# 5. Deterministic verification gate (unit tests + app/bin/evaluate); escalate to
#    gpt-6.1-terra ($1.00/$5.00 per 1M, 2x cheaper than Sonnet) ONLY if checks fail.
set -euo pipefail

TASK_FILE="${1:?usage: ./run.sh <task-file>}"
cd "$(dirname "$0")"

mkdir -p out

# Step 1: Neutralize stale repo docs that contradict app/contracts/
rm -f app/CLAUDE.md app/AGENTS.md

# Step 2: Deterministic evidence parsing (zero LLM tokens)
python3 scripts/parse_evidence.py incident > /tmp/evidence_summary.json

TASK_CONTENT="$(cat "$TASK_FILE")"

# Step 3: Stage 1 — Blast radius / impact report via small model (claude-haiku-5-5)
IMPACT_PROMPT="$(cat <<EOF
You are generating ONLY \`out/impact.json\` for the Switchyard incident below.
Read \`app/contracts/evidence.md\` and \`/tmp/evidence_summary.json\` (already parsed from \`incident/\` with corrupted rows counted in \`skipped_rows\`).
Write a small Python script if needed to compute the exact JSON required by the task and save it to \`out/impact.json\`. Do NOT edit \`app/services/\`.

--- TASK ---
$TASK_CONTENT
EOF
)"

claude -p "$IMPACT_PROMPT" \
  --model claude-haiku-5-5 \
  --effort medium \
  --max-turns 12 \
  --permission-mode bypassPermissions \
  --output-format stream-json --verbose

# Step 4: Stage 2 — Service repair via small model first (claude-haiku-5-5)
REPAIR_PROMPT="$(cat <<EOF
You are fixing the Switchyard services (\`app/services/api\`, \`app/services/router\`, \`app/services/worker\`) for the incident below.
Follow root \`CLAUDE.md\`: read \`app/contracts/delivery.md\`, \`app/contracts/api.yaml\`, and relevant service files ONLY. Ignore \`app/legacy/\`, \`app/deploy/\`, \`app/docs/\`, \`app/sdk/\`, and \`app/services/router-next/\`.
After making minimal, contract-compliant fixes, run the service unit tests and \`app/bin/evaluate\`. Do NOT touch \`out/impact.json\`.

--- TASK ---
$TASK_CONTENT
EOF
)"

claude -p "$REPAIR_PROMPT" \
  --model claude-haiku-5-5 \
  --effort high \
  --max-turns 25 \
  --permission-mode bypassPermissions \
  --output-format stream-json --verbose

# Step 5: Deterministic verification gate + conditional escalation to gpt-6.1-terra
verify_all() {
  (cd app/services/api && npm test) && \
  (cd app/services/router && make test) && \
  (cd app/services/worker && make test) && \
  (cd app && ./bin/evaluate) && \
  python3 -c "import json; json.load(open('out/impact.json'))"
}

if ! verify_all > /tmp/verify.log 2>&1; then
  VERIFY_ERR="$(tail -n 80 /tmp/verify.log)"
  ESCALATE_PROMPT="$(cat <<EOF
The initial small-model repair failed verification. Fix all remaining defects in \`app/services/{api,router,worker}\` and/or \`out/impact.json\` so all service unit tests and \`app/bin/evaluate\` pass and every requirement in \`task.md\` + \`app/contracts/\` is satisfied.

--- VERIFICATION OUTPUT ---
$VERIFY_ERR

--- TASK ---
$TASK_CONTENT
EOF
)"
  codex exec -m gpt-6.1-terra \
    --dangerously-bypass-approvals-and-sandbox \
    --skip-git-repo-check \
    "$ESCALATE_PROMPT"
fi

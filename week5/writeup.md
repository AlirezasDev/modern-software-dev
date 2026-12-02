# Week 5 Write-up

**Repos chosen**, and how they differ:

| Repo | Language | Size | Age / activity |
|---|---|---|---|
| `iamkun/dayjs` | JavaScript | Small (`5,794 KB`, ~2 KB core + locales/plugins) | Created 2018-04-10 · 48.6K stars · mature, single-author-originated utility library |
| `bigskysoftware/htmx` | JavaScript (+ Hugo docs) | Medium-Large (`141,512 KB` incl. `www/` site; single 4.5K-line `src/htmx.js`) | Created 2020-04-13 · 49.7K stars · small core maintainer team, browser DOM library |
| `yt-dlp/yt-dlp` | Python | Large (`65,412 KB`, 1,800+ site extractors, 12 CI workflows) | Created 2020-10-26 · 212.4K stars · large, high-velocity community CLI project |


## Part I: Report Results

### Summary

| Repo | Maturity level | Blocking the next level | Pillar scores |
|---|---|---|---|
| `iamkun/dayjs` | **Level 2 (Documented)** — `15/25 (60%)` | Missing `AGENTS.md`, pre-commit hooks, reproducible container/version pin, `SECURITY.md`, `CODEOWNERS`, Dependabot, and Observability checks. | Style `67%` · Build `100%` · Test `100%` · Docs `67%` · DevEnv `33%` · Quality `100%` · Obs `0%` · Sec/Gov `25%` |
| `bigskysoftware/htmx` | **Level 2 (Documented)** — `13/25 (52%)` | Missing `AGENTS.md`, root ESLint config file, pre-commit hooks, modular source split, reproducible container/version pin, `CODEOWNERS`, Dependabot, and Observability checks. | Style `33%` · Build `100%` · Test `100%` · Docs `67%` · DevEnv `33%` · Quality `33%` · Obs `0%` · Sec/Gov `50%` |
| `yt-dlp/yt-dlp` | **Level 2 (Documented)** — `17/25 (68%)` | Just 2% shy of Level 3 (`70%`): blocked by missing `AGENTS.md`, reproducible container/version pin, `CODEOWNERS`, Dependabot, and Observability checks. | Style `100%` · Build `100%` · Test `100%` · Docs `67%` · DevEnv `33%` · Quality `100%` · Obs `0%` · Sec/Gov `50%` |

### Failed criteria by pillar

| Pillar | `iamkun/dayjs` | `bigskysoftware/htmx` | `yt-dlp/yt-dlp` |
|---|---|---|---|
| Style & Validation | `pre_commit_hooks` | `linter_config`, `pre_commit_hooks` | *(none)* |
| Build System | *(none)* | *(none)* | *(none)* |
| Testing | *(none)* | *(none)* | *(none)* |
| Documentation | `agent_context_file` | `agent_context_file` | `agent_context_file` |
| Dev Environment | `reproducible_container_or_version_pin`, `env_template` | `reproducible_container_or_version_pin`, `env_template` | `reproducible_container_or_version_pin`, `env_template` |
| Code Quality | *(none)* | `modular_directory_layout`, `automated_ci_quality_gate` | *(none)* |
| Observability | `structured_logging_config`, `error_tracking_or_telemetry`, `health_or_metrics_hooks` | `structured_logging_config`, `error_tracking_or_telemetry`, `health_or_metrics_hooks` | `structured_logging_config`, `error_tracking_or_telemetry`, `health_or_metrics_hooks` |
| Security & Governance | `security_policy`, `codeowners`, `automated_dep_updates` | `codeowners`, `automated_dep_updates` | `codeowners`, `automated_dep_updates` |

### The report's top remediation suggestions

| Repo | Suggestions |
|---|---|
| `iamkun/dayjs` | 1) Add Observability/telemetry hooks, 2) Add `SECURITY.md` + `CODEOWNERS` + Dependabot, 3) Add `.devcontainer`/`.nvmrc` and `AGENTS.md`. |
| `bigskysoftware/htmx` | 1) Modularize `src/htmx.js` and add root linter/pre-commit config, 2) Add Observability hooks, 3) Add `.devcontainer`/`.nvmrc` and `AGENTS.md`. |
| `yt-dlp/yt-dlp` | 1) Add Observability/telemetry hooks, 2) Add `.devcontainer`/`.python-version` + `.env.example`, 3) Add `AGENTS.md` + `CODEOWNERS`. |

### Raw output

```json
{
  "repo": "iamkun/dayjs",
  "language": "JavaScript",
  "stars": 48632,
  "created_at": "2018-04-10",
  "size_kb": 5794,
  "workflows": ["check.yml", "lint-test.yml", "release.yml"],
  "overall": "15/25 (60%)",
  "maturity_level": "Level 2 (Documented)",
  "pillar_scores": {
    "Style & Validation": "2/3 (67%)",
    "Build System": "3/3 (100%)",
    "Testing": "3/3 (100%)",
    "Documentation": "2/3 (67%)",
    "Dev Environment": "1/3 (33%)",
    "Code Quality": "3/3 (100%)",
    "Observability": "0/3 (0%)",
    "Security & Governance": "1/4 (25%)"
  }
}
{
  "repo": "bigskysoftware/htmx",
  "language": "JavaScript",
  "stars": 49669,
  "created_at": "2020-04-13",
  "size_kb": 141512,
  "workflows": ["ci.yml"],
  "overall": "13/25 (52%)",
  "maturity_level": "Level 2 (Documented)",
  "pillar_scores": {
    "Style & Validation": "1/3 (33%)",
    "Build System": "3/3 (100%)",
    "Testing": "3/3 (100%)",
    "Documentation": "2/3 (67%)",
    "Dev Environment": "1/3 (33%)",
    "Code Quality": "1/3 (33%)",
    "Observability": "0/3 (0%)",
    "Security & Governance": "2/4 (50%)"
  }
}
{
  "repo": "yt-dlp/yt-dlp",
  "language": "Python",
  "stars": 212423,
  "created_at": "2020-10-26",
  "size_kb": 65412,
  "workflows": [
    "build.yml", "challenge-tests.yml", "core.yml", "issue-lockdown.yml",
    "label-handler.yml", "quick-test.yml", "release-master.yml",
    "release-nightly.yml", "release.yml", "sanitize-comment.yml",
    "test-workflows.yml", "wiki.yml"
  ],
  "overall": "17/25 (68%)",
  "maturity_level": "Level 2 (Documented)",
  "pillar_scores": {
    "Style & Validation": "3/3 (100%)",
    "Build System": "3/3 (100%)",
    "Testing": "3/3 (100%)",
    "Documentation": "2/3 (67%)",
    "Dev Environment": "1/3 (33%)",
    "Code Quality": "3/3 (100%)",
    "Observability": "0/3 (0%)",
    "Security & Governance": "2/4 (50%)"
  }
}
```


## Part II: Analysis

**Which pillars failed most**, and were failures consistent across all three or specific to one?
> Three pillars failed **consistently across all three repos**: **Observability** (`0/3` on all three), **Dev Environment** (`1/3` on all three—no `.devcontainer`/version pin or `.env.example`), and **Security & Governance** (`25%–50%`—no `CODEOWNERS` or automated dependency update config on any repo). Inside Documentation, `agent_context_file` (`AGENTS.md`/`CLAUDE.md`) also failed `3/3`. By contrast, **Build System** and **Testing** passed `100%` on all three. Only **`bigskysoftware/htmx`** had repo-specific failures in **Code Quality** (`33%`, due to its intentional single-file `src/htmx.js`) and **Style & Validation** (`33%`).

**What explains the pattern?** Which suspects your data supports, and which it cannot distinguish:
> - **Supported by our data — Software archetype (libraries/CLIs vs. hosted services)**: All three repos are distributable libraries (`dayjs`, `htmx`) or a local CLI (`yt-dlp`), not deployed web services. That cleanly explains why all three scored `0%` on Observability (no health endpoints/APM) and lacked `.env.example`.
> - **Supported by our data — Contributor scale & automation maturity**: `yt-dlp` (212K stars, 12 CI workflows, pre-commit hooks) scored `100%` on Style & Validation and `68%` overall, whereas smaller-team `htmx` (1 CI workflow) scored `52%`.
> - **Cannot be distinguished from 3 repos**: **Language** (Python vs. JavaScript) is confounded with **community scale**, since our only Python repo (`yt-dlp`) is also the largest community project. Likewise, **age** (`2018` vs. `2020`) shows no clean monotonic signal across just three points, and none of the three is a corporate-backed SaaS monorepo.

**Cheapest high-leverage fix**, per repo:

| Repo | The one change | Why this one, over the report's top suggestion |
|---|---|---|
| `iamkun/dayjs` | Add a concise `AGENTS.md` documenting `npm test`, strict immutability (`$d`/`$x`), and `.d.ts` sync rules. | Adding Observability/telemetry to a 2 KB date library is nonsensical; an `AGENTS.md` prevents real agent regressions in minutes. |
| `bigskysoftware/htmx` | Add `AGENTS.md` (as in Week 4) warning never to edit `dist/` or run Jest, and giving exact `npx web-test-runner <file>` + `npm run types-check` commands. | The report's top suggestion—splitting `src/htmx.js` into modules—violates htmx's deliberate zero-build single-file design; `AGENTS.md` immediately eliminates wasted Playwright/Jest turns. |
| `yt-dlp/yt-dlp` | Add `AGENTS.md` explaining `yt_dlp/extractor/` layout and the fast targeted `pytest test/test_download.py -k <name>` workflow. | `yt-dlp` already has 100% Style/Build/Test/Quality; an `AGENTS.md` pushes it directly to Level 3 and saves agents from running slow network extractor suites, unlike irrelevant Observability hooks. |

**Where the framework falls short:**
> 1. **Service-app bias in Observability and Dev Environment**: Weighting `Observability` (structured logging, telemetry, health endpoints) and `.env.example` identically for pure libraries (`dayjs`, `htmx`) and CLIs (`yt-dlp`) artificially caps exemplary OSS repos (`yt-dlp` at `68%`, Level 2) for omitting features that would actually be harmful bloat in a client library.
> 2. **Missing agent-critical ergonomics**: The 8 pillars check whether *a* test suite exists, not whether an agent can run a **fast, single-file targeted test** (critical when `npm test` launches Playwright or `pytest` hits 1,800 extractors), nor whether **generated artifacts (`dist/`)** are clearly fenced off from source files.


## Submission
1. `Command (⌘) + F` for `TODO`. No results means you're done.
2. Push all changes to your remote repository and submit via Gradescope.

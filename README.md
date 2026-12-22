# Stanford CS146S — The Modern Software Developer (Completed Assignments)

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Stack-FastAPI%20%7C%20SQLite%20%7C%20Node.js-informational.svg)]()

Completed coursework assignments for **[CS146S: The Modern Software Developer](https://themodernsoftware.dev)** (Stanford University, Fall 2025 / Fall 2026), covering LLM prompting/RAG/tool-calling workflows, AI-assisted full-stack engineering, MCP servers, coding agents, security auditing, and multi-stack web apps.

*(Starter repository adapted from Stanford CS146S course materials.)*

## Topics & Implementations Index

| Directory | Focus / Deliverables | Key Stack & Artifacts |
|---|---|---|
| `week1/` | Prompting & LLM Patterns: k-shot, Chain-of-Thought, Self-Consistency, Reflexion, RAG, and Tool Calling | Python (`llm_client.py`, `rag.py`, `tool_calling.py`, `reflexion.py`) |
| `week2/` | Action-Item Extractor Web App (REST routers, SQLite persistence, extraction service, frontend & tests) | FastAPI, SQLite, pytest (`app/`, `frontend/`, `tests/`, `writeup.md`) |
| `week3/` | Custom Server & Testing Suite | Python (`server/`, `tests/`) |
| `week4/` | Autonomous Coding Agents & Custom Slash Commands (`CLAUDE.md`, `.claude/agents/`, `.claude/commands/`) | FastAPI backend, frontend, pre-commit, Makefile (`writeup.md`) |
| `week5/` | Agentic Terminal Workflows (`.warp/`, full-stack backend + frontend, docs) | Python, Makefile, pre-commit (`writeup.md`) |
| `week6/` | Web Application Security & Hardening | FastAPI, SQLAlchemy, Pydantic, Jinja2 (`requirements.txt`, `writeup.md`) |
| `week7/` | Code Review, Testing & Quality Automation | Python, Makefile, pre-commit (`writeup.md`) |
| `week8/` | **DevPulse** Multi-Stack Implementations: v1 FastAPI+SQLite, v2 Node.js ESM SPA, v3 Python WSGI SSR | Python (FastAPI/WSGI), Node.js ESM (`package.json`, `writeup.md`) |

## How to Build / Run

Environment setup (Python 3.12 + Poetry, verified from `pyproject.toml`):

```bash
git clone https://github.com/AlirezasDev/modern-software-dev.git
cd modern-software-dev

# Install Python dependencies via Poetry
poetry install --no-interaction

# Example: run Week 8 Node.js ESM app & tests
cd week8/v2-node-http-json-spa
npm test
npm start
```

Refer to each `weekN/README.md` or `weekN/Makefile` for week-specific run and test targets.

## License & Contact

- **License:** See repository `LICENSE` file (if present); otherwise all rights reserved for educational/portfolio viewing.
- **Author:** [Alireza Sepehri](https://github.com/AlirezasDev) · [LinkedIn](https://www.linkedin.com/in/alsep/) · [alsep.ir](https://alsep.ir)

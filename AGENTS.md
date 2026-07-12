# AGENTS.md

## Tech Stack
- Python 3.12
- uv – packaging and virtual environment
- ruff – linting & formatting
- pytest – testing

## Development Workflow (Two‑Step)

1. **Spec first** – Before any code change, propose a clear spec (scope, behaviour, edge cases, version impact) and get user confirmation.
2. **Implement** – Only after spec approval, write the actual code. Keep changes small and testable.

## Commit & Versioning Standards

- **Commits**: Follow [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `refactor:`, `chore:`, etc.).
- **Versioning**: Follow [Semantic Versioning](https://semver.org/) (MAJOR.MINOR.PATCH) based on commit types.
- **Changelog**: Update `CHANGELOG.md` per [Keep a Changelog](https://keepachangelog.com/) for every notable change (Added, Changed, Deprecated, Removed, Fixed, Security).

## Development Preference

- Give me **one small decision at a time**.
- Explain trade‑offs for each option.
- Show working code **only for the step I confirm**.
- Never commit directly – propose changes and wait for my review.
- **Never auto-clean output directories** (`dist/`, `build/`, `*.pyc`, `__pycache__/`, `output/`).
  - Let the build tool handle cleaning (e.g., `uv clean`, `pytest --cache-clear`).
  - If unsure, ask before removing anything.
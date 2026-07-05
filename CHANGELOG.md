# Changelog

All notable changes to Continuity follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [0.3.1] — 2026-07-05

### Fixed

- **CLI entry point:** `main()` function now correctly calls `cli()` without positional arguments, allowing Click to handle sys.argv parsing. Fixes command invocation via setuptools entry point.
- **PyPI publish workflow:** Added `id-token: write` permission and migrated from API token authentication to OIDC trusted publishing for enhanced security. PyPI project must be configured with GitHub as a trusted publisher.

## [0.3.0] — 2026-05-07

### Added — system maturity

- **`## This Week`** section in `CONTINUITY.md` — a hard-capped (3 items) weekly priority list. The agent now picks from `## This Week` first, then falls back to `## Active Tasks`.
- **`## Blockers`** section — explicit `Item / Since / Why / Unblock / Owner of unblock` records. Stale tasks (Last Verified >14 days) auto-flag here on Monday cycles.
- **`## Decisions Log`** section — index of architectural decision records. ADRs live as `docs/decisions/NNNN-slug.md`.
- **`## Retro Log`** section — Friday cycles append a `### YYYY-Www retro (date)` entry with shipped / slipped / promote bullets, derived automatically from cycle results.
- **Per-task fields:** `Tracker`, `Last Verified`, `Next Check`. Every task ties to a real ticket and gets re-verified on a schedule.
- **Cadence checks** in the runtime:
  - Monday: staleness sweep flags `Last Verified` >14 days into `## Blockers`.
  - Friday: retro entry appended.
  - First cycle of Jan / Apr / Jul / Oct: quarterly prune moves >90-day history to `archive/CONTINUITY-YYYY-QN.md` and enforces a ≤200-line cap.
- **`continuity init [path]`** CLI command. Copies a packaged template into the target project. `--with-claude-md` also writes a minimal user-facing CLAUDE.md. `--force` overwrites.
- **`continuity migrate --to 0.3`** CLI command. Idempotently adds the new sections and task fields to a v0.2 file; backs up to `history/` first.
- **State APIs:** `append_blocker`, `append_retro`, `migrate_to_v03`, `staleness_check`, `quarterly_prune`, `bump_last_verified`.
- `docs/SYSTEM_MATURITY.md` — rationale for the v0.3 gap fixes.
- `CHANGELOG.md` (this file).
- CI: `.github/workflows/test.yml` (pytest matrix, Python 3.11 + 3.12); `.github/workflows/publish.yml` (PyPI on `v*.*.*` tag, requires `PYPI_API_TOKEN` secret).
- 16 new tests covering parser fields, staleness, blocker/retro idempotency, migrate idempotency, and quarterly prune.

### Fixed

- Editable install (`pip install -e .`) failed in clean venvs because setuptools auto-discovery picked up the runtime `history/` directory as a package. `pyproject.toml` now sets `[tool.setuptools.packages.find] include = ["continuity*"]`.
- Replaced deprecated `License :: OSI Approved :: MIT License` classifier with the SPDX `license = "MIT"` expression.

### Changed

- Bumped `version` to `0.3.0` in `pyproject.toml` and `continuity/__init__.py`.
- README rewritten around the v0.3 maturity additions; Quick Start now uses `pip install continuity-agent && continuity init` instead of `git clone`.
- Bumped classifier from `Development Status :: 3 - Alpha` to `Development Status :: 4 - Beta`.

### Backwards compatibility

A v0.2 `CONTINUITY.md` continues to parse and run without manual intervention. Missing v0.3 fields default to empty strings; missing sections are simply not surfaced. Run `continuity migrate --to 0.3` when you're ready to opt in.

## [0.2.0] — earlier

- Action-driven state. `## Active Tasks` blocks with `Status` / `Success Criteria` / `Outcome`.
- Self-learning `## Lessons` section consulted before every cycle.
- Live heartbeat dashboard (`serve.py`, `heartbeat.html`).
- `/api/state` endpoint.

## [0.1.0] — initial

- Single-file state model (`CONTINUITY.md`).
- Basic CLI: `run`, `status`, `tasks`, `lessons`, `history`.
- Claude API decision engine and swarm orchestrator.

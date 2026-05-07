# Continuity v0.3.0 — Publish-Ready Agent Prompt

Paste the block below into a fresh Claude Code session opened in `~/Projects/Continuity`. The agent is fully self-contained — no further instructions needed. Review its plan checkpoint before approving execution.

---

## Prompt

You are working in `/Users/grao/Projects/Continuity` — the public Continuity Framework repo (https://github.com/mindweave-tech/continuity, MIT-licensed, owned by Gaurav at Mindweave Technologies). It's a Python package (`continuity-agent`) plus a markdown bootstrap template (`continuity-framework.md`) plus a small Flask dashboard (`serve.py` / `heartbeat.html`).

Your job: take the v0.3.0 system-maturity additions that just landed (`continuity-framework.md` updated to v0.3.0; `docs/SYSTEM_MATURITY.md` created) and finish the work to **ship v0.3.0 publicly**, ready for users to `pip install continuity-agent` and `npx`-equivalent bootstrap a new project.

### What's already in place (don't re-do)

- `continuity-framework.md` is at v0.3.0 with `## This Week`, `## Blockers`, `## Decisions Log`, `## Retro Log`, the `Last Verified` / `Next Check` / `Tracker` task fields, and the Mon/Fri/Quarterly cadence-checks section.
- `docs/SYSTEM_MATURITY.md` explains the v0.3 rationale and 5 gap fixes.
- `pyproject.toml` is at `0.1.0`, README claims v0.2.0, repo has GH Actions cron in `.github/workflows/continuity.yml`.

### What you need to deliver

**1. Audit before you write.** First, do all of these and report findings before any edits:
- `git status`, `git log --oneline -20`, `git remote -v`
- Read `README.md`, `pyproject.toml`, `continuity/cli.py`, `continuity/runtime.py`, `continuity/state.py`
- Confirm whether the framework template is referenced from the runtime (does `continuity init` actually copy it?)
- Check if there's an `__init__.py` version constant that needs bumping
- Run `pip install -e .` in a venv and `continuity --help`; capture any breakage

Stop and surface findings. Do NOT proceed to edits until I approve the plan.

**2. Bring the runtime in line with v0.3.**
- Bump `pyproject.toml` `version` to `0.3.0` and any `__version__` constant.
- Update `continuity/state.py` so the parser/serializer recognizes the new task fields (`Tracker`, `Last Verified`, `Next Check`) — backwards-compatible, missing fields default to `None` or today's date, no crash on a v0.2 file.
- Update `continuity/runtime.py` so the cycle:
  - On Monday, runs the staleness check (`Last Verified` >14 days → flag into `## Blockers`).
  - On Friday, appends a `## Retro Log` entry with the 3 questions filled by the core agent.
  - On the first cycle of Jan/Apr/Jul/Oct, runs the quarterly prune (move >90-day entries to `archive/CONTINUITY-YYYY-QN.md`, enforce ≤200 lines).
  - Reads `## This Week` first when picking the next task; if nothing in This Week, falls back to `## Active Tasks`.
- Add a `continuity migrate --to 0.3` subcommand that idempotently adds the missing v0.3 headers to a v0.2 CONTINUITY.md. Idempotent = safe to run twice.

**3. Tests.**
- New tests in `tests/` for: state-parser handles v0.3 fields; staleness check flags correctly; retro entry appends correctly; quarterly prune respects 200-line cap; migrate is idempotent.
- All existing tests must still pass. Use `pytest -q`.

**4. Docs.**
- Update `README.md` to v0.3.0: new headline mentions "system maturity" or "self-correcting"; add a short "What's new in 0.3" section linking to `docs/SYSTEM_MATURITY.md`; update the Format Reference snippet to include the new fields; bump the footer version line.
- Update `continuity_framework_doc.html` if it ships rendered docs (regenerate if there's a build step; otherwise mirror README changes manually).
- Add `CHANGELOG.md` if missing; add a `## [0.3.0] - 2026-05-07` entry summarizing the system-maturity additions.

**5. CI.**
- Add a `.github/workflows/test.yml` running `pytest` on push and PR (Python 3.11 + 3.12 matrix).
- Add a `.github/workflows/publish.yml` that publishes to PyPI on tag `v*.*.*` push using `PYPI_API_TOKEN` secret. Use `pypa/gh-action-pypi-publish@release/v1`. Print a clear comment in the workflow saying the secret needs to be set in repo settings.
- The existing `continuity.yml` cron should keep working — verify it runs on the v0.3 state file without breakage.

**6. Bootstrap polish.**
- Confirm `continuity init [path]` exists and copies `continuity-framework.md` → `<path>/CONTINUITY.md`. If it doesn't, add it. This is the user-facing "drop into any project" path advertised in the README.
- Add a `--with-claude-md` flag that also writes a minimal `CLAUDE.md` telling Claude Code to read CONTINUITY.md first — copy from `CLAUDE.md` in this repo if it's the canonical version, otherwise template it.

**7. Pre-publish checklist (run; report results).**
- `pip install -e .` clean install works.
- `pytest -q` all green.
- `python -m build` produces a wheel + sdist with no warnings.
- `twine check dist/*` passes.
- `continuity init /tmp/continuity-test` produces a working CONTINUITY.md and `continuity run` doesn't crash on it.
- README renders correctly on PyPI preview (use `python -m readme_renderer README.md` or equivalent).

**8. Release.**
- Commit changes in logical chunks: (a) state/runtime v0.3 support, (b) tests, (c) docs+changelog, (d) CI workflows, (e) version bump.
- Tag `v0.3.0` annotated.
- **Do NOT push the tag or open a PR yet.** Stop, summarize what's ready, and surface the diff for my review. I'll push and trigger publish.

### Operating rules

- Use the `superpowers:test-driven-development` skill if it applies (write failing test → implement → green).
- Use `verification-before-completion` before claiming any step done.
- No new dependencies unless absolutely necessary; if you add one, justify it in the commit message.
- Keep README ≤300 lines; if you grow it, push detail to `docs/`.
- Backwards compatibility is required — a v0.2 CONTINUITY.md must continue to run without manual intervention; the migration is opt-in.
- Do not edit `MindWeave/niptao/CONTINUITY.md` or anything outside `~/Projects/Continuity`.

### What "ready to publish" means

When you stop, I should be able to:
1. `git push && git push --tags`
2. The publish workflow uploads `continuity-agent==0.3.0` to PyPI.
3. A new user runs `pip install continuity-agent && continuity init my-project && cd my-project && continuity run` and the framework works first try.
4. The README on GitHub and PyPI explains v0.3 system-maturity additions in plain language someone can grasp in 60 seconds.

Begin with step 1 (audit). Report findings. Wait for approval.

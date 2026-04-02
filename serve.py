"""
Continuity Nerve — SSE server + API.
Watches pulse.json → pushes to heartbeat.html.
Parses CONTINUITY.md → serves structured state via /api/state.

    python serve.py          # http://localhost:5111
"""

import asyncio, json, os, time
from datetime import datetime, timezone
from pathlib import Path
from aiohttp import web

ROOT = Path(__file__).parent
PULSE = ROOT / "pulse.json"
STATE = ROOT / "CONTINUITY.md"

# ─── Helpers ─────────────────────────────────────────────────────────

def parse_state():
    """Parse CONTINUITY.md into structured JSON."""
    if not STATE.exists():
        return {"error": "CONTINUITY.md not found"}

    raw = STATE.read_text(encoding="utf-8")
    import re

    def extract_section(heading):
        pattern = re.compile(
            rf"^## {re.escape(heading)}\s*\n(.*?)(?=\n## |\Z)",
            re.DOTALL | re.MULTILINE,
        )
        m = pattern.search(raw)
        return m.group(1).strip() if m else ""

    def parse_blocks(text, start_key):
        blocks = []
        current = None
        for line in text.split("\n"):
            kv = re.match(r"^- \*\*(.+?):\*\*\s*(.*)", line)
            if kv:
                key, val = kv.group(1), kv.group(2).strip()
                if key == start_key:
                    if current:
                        blocks.append(current)
                    current = {key: val}
                elif current is not None:
                    current[key] = val
        if current:
            blocks.append(current)
        return blocks

    # Identity
    operator = ""
    org = ""
    mission = ""
    m = re.search(r"\*\*Operator:\*\*\s*(.+)", raw)
    if m: operator = m.group(1).strip()
    m = re.search(r"\*\*Organization:\*\*\s*(.+)", raw)
    if m: org = m.group(1).strip()
    m = re.search(r"\*\*Mission:\*\*\s*(.+)", raw)
    if m: mission = m.group(1).strip()

    # Tasks
    tasks_section = extract_section("Active Tasks")
    tasks = parse_blocks(tasks_section, "Task")

    # Backlog
    backlog_section = extract_section("Backlog")
    backlog = parse_blocks(backlog_section, "Task")

    # Lessons
    lessons_section = extract_section("Lessons")
    lessons = []
    if lessons_section and "*No lessons yet" not in lessons_section:
        lessons = parse_blocks(lessons_section, "Lesson")

    # Last Run
    last_run = {}
    lr_section = extract_section("Last Run")
    if lr_section and "*No runs yet" not in lr_section:
        for key in ["Timestamp", "Cycle ID", "Duration", "Tasks Attempted",
                     "Tasks Completed", "Tasks Failed"]:
            m = re.search(rf"\*\*{key}:\*\*\s*(.+)", lr_section)
            if m:
                last_run[key.lower().replace(" ", "_")] = m.group(1).strip()

    # Blockers (from Last Run)
    blockers = []
    blockers_match = re.search(r"### Blockers\n(.*?)(?=\n###|\n## |\Z)", raw, re.DOTALL)
    if blockers_match:
        blockers = [
            line.lstrip("- ").strip()
            for line in blockers_match.group(1).strip().split("\n")
            if line.strip().startswith("- ") and line.strip() != "- None"
        ]

    # Health status
    status_counts = {}
    for t in tasks:
        s = t.get("Status", "UNKNOWN")
        status_counts[s] = status_counts.get(s, 0) + 1

    health = "IDLE"
    if status_counts.get("IN_PROGRESS", 0) > 0:
        health = "RUNNING"
    elif status_counts.get("BLOCKED", 0) > 0 and status_counts.get("TODO", 0) == 0:
        health = "STUCK"
    elif status_counts.get("TODO", 0) > 0:
        health = "READY"
    elif all(t.get("Status") in ("DONE", "SKIPPED") for t in tasks) and tasks:
        health = "COMPLETE"

    # Staleness check
    if last_run.get("timestamp"):
        try:
            last_ts = datetime.fromisoformat(last_run["timestamp"])
            age_hours = (datetime.now(timezone.utc) - last_ts).total_seconds() / 3600
            if age_hours > 24:
                health = "STALE"
        except (ValueError, TypeError):
            pass

    return {
        "identity": {
            "operator": operator,
            "organization": org,
            "mission": mission,
        },
        "health": health,
        "tasks": tasks,
        "backlog": backlog,
        "lessons": lessons,
        "last_run": last_run,
        "blockers": blockers,
        "status_counts": status_counts,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


# ─── Routes ──────────────────────────────────────────────────────────

async def index(req):
    return web.FileResponse(ROOT / "heartbeat.html")

async def state_raw(req):
    md = STATE.read_text() if STATE.exists() else "# No state file found"
    return web.Response(text=md, content_type="text/markdown")

async def state_json(req):
    data = parse_state()
    return web.json_response(data)

async def stream(req):
    resp = web.StreamResponse()
    resp.content_type = "text/event-stream"
    resp.headers["Cache-Control"] = "no-cache"
    resp.headers["Access-Control-Allow-Origin"] = "*"
    await resp.prepare(req)
    last_mtime = 0
    while True:
        try:
            mt = os.path.getmtime(PULSE)
            if mt != last_mtime:
                last_mtime = mt
                data = PULSE.read_text()
                await resp.write(f"data: {data}\n\n".encode())
            await asyncio.sleep(0.3)
        except (ConnectionResetError, ConnectionError):
            break
    return resp

app = web.Application()
app.router.add_get("/", index)
app.router.add_get("/state", state_raw)
app.router.add_get("/api/state", state_json)
app.router.add_get("/stream", stream)
app.router.add_static("/static", ROOT)

if __name__ == "__main__":
    web.run_app(app, port=5111)

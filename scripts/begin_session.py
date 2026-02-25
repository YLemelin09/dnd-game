#!/usr/bin/env python3
"""
Begin Session helper script - safe session initialization.

Behavior:
- Creates the next `sessions/NNN-session.md` file (unless the latest session is already ACTIVE).
- Validates core canon files.
- Synchronizes entity art statuses to `rendered` when PNG files exist.
- Resets transient runtime files (`canon/dice-log.md`) and marks a session start timestamp in `canon/time.json`.
- Prints a readiness summary without advancing in-world time or changing story state.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import json
import re
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SESSIONS = ROOT / "sessions"
CANON = ROOT / "canon"
ENTITY_ROOTS = [ROOT / "npcs", ROOT / "locations", ROOT / "items"]
SESSION_RE = re.compile(r"^(?P<num>\d+)-session\.md$")
ALLOWED_ART_STATUSES = {"missing", "suggested", "copied", "rendered", "skipped"}


@dataclass
class SessionSelection:
    number: int
    path: Path
    created: bool
    timestamp: str


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def append_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="") as f:
        f.write(text)


def read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(read_text(path))
    except FileNotFoundError:
        raise SystemExit(f"Missing required file: {path.relative_to(ROOT)}")
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {path.relative_to(ROOT)}: {exc}")
    if not isinstance(data, dict):
        raise SystemExit(f"Expected JSON object in {path.relative_to(ROOT)}")
    return data


def write_json(path: Path, data: dict[str, Any]) -> None:
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def validate_markdown_required(path: Path) -> str:
    if not path.exists():
        raise SystemExit(f"Missing required file: {path.relative_to(ROOT)}")
    text = read_text(path)
    if not text.strip():
        raise SystemExit(f"Required file is empty: {path.relative_to(ROOT)}")
    return text


def latest_session_file() -> tuple[int, Path] | None:
    latest: tuple[int, Path] | None = None
    for p in sorted(SESSIONS.glob("*-session.md")):
        m = SESSION_RE.match(p.name)
        if not m:
            continue
        num = int(m.group("num"))
        if latest is None or num > latest[0]:
            latest = (num, p)
    return latest


def session_is_active(path: Path) -> bool:
    if not path.exists():
        return False
    header = "\n".join(read_text(path).splitlines()[:10])
    return bool(re.search(r"(?m)^Status:\s*ACTIVE\s*$", header))


def ensure_active_session_file() -> SessionSelection:
    SESSIONS.mkdir(parents=True, exist_ok=True)
    now = utc_now_iso()
    latest = latest_session_file()
    if latest and session_is_active(latest[1]):
        return SessionSelection(number=latest[0], path=latest[1], created=False, timestamp=now)

    next_num = 1 if latest is None else latest[0] + 1
    path = SESSIONS / f"{next_num:03d}-session.md"
    if not path.exists():
        content = (
            f"# Session {next_num:03d}: {now}\n"
            "Status: ACTIVE\n\n"
            "---\n\n"
            f"### Scene 1 — Session Start ({now})\n"
            "- Session initialized.\n"
            "- Awaiting first player action.\n"
            "Entities touched: none\n"
            "Dice: none\n"
            "Mechanical deltas: none\n"
            "Canon deltas to apply: none\n\n"
        )
        write_text(path, content)
        return SessionSelection(number=next_num, path=path, created=True, timestamp=now)

    # If the file somehow exists already, do not overwrite it.
    return SessionSelection(number=next_num, path=path, created=False, timestamp=now)


def ensure_initial_scene_placeholder(path: Path, timestamp: str) -> None:
    """Ensure the active session file is not left empty of scene blocks."""
    if not path.exists():
        return
    text = read_text(path)
    if re.search(r"(?m)^###\s+Scene\s+\d+\s+—", text):
        return
    append_text(
        path,
        (
            f"\n### Scene 1 — Session Start ({timestamp})\n"
            "- Session initialized.\n"
            "- Awaiting first player action.\n"
            "Entities touched: none\n"
            "Dice: none\n"
            "Mechanical deltas: none\n"
            "Canon deltas to apply: none\n"
        ),
    )


def normalize_art_status(status: str) -> str:
    status = (status or "").strip()
    if status == "prompt_copied":
        return "copied"
    if status in ALLOWED_ART_STATUSES:
        return status
    return status or "missing"


def sync_entity_art_statuses() -> tuple[int, int]:
    """Return (updated_to_rendered_count, missing_art_count)."""
    updated = 0
    missing = 0

    for root in ENTITY_ROOTS:
        if not root.exists():
            continue
        for md in sorted(root.rglob("*.md")):
            text = read_text(md)
            m_path = re.search(r"(?m)^Path:\s*(.+?)\s*$", text)
            m_status = re.search(r"(?m)^Status:\s*(.+?)\s*$", text)
            art_path = m_path.group(1).strip() if m_path else ""
            status = normalize_art_status(m_status.group(1) if m_status else "missing")
            png_exists = bool(art_path) and (ROOT / art_path).exists()

            new_status = status
            if png_exists and status != "rendered":
                new_status = "rendered"
            elif not png_exists:
                if status == "rendered":
                    # Do not silently downgrade rendered here; just count as missing.
                    pass
                elif status not in ALLOWED_ART_STATUSES or status == "missing":
                    pass

            if m_status and new_status != m_status.group(1).strip():
                text = re.sub(r"(?m)^Status:\s*.+?$", f"Status: {new_status}", text, count=1)
                write_text(md, text)
                if new_status == "rendered":
                    updated += 1

            if not png_exists:
                # Count missing art for entities without a rendered file path on disk.
                missing += 1

    return updated, missing


def update_index_statuses_from_files() -> None:
    """Best-effort sync of art statuses in index JSON files from actual PNG presence."""
    for rel, key in [
        ("npcs/npc-index.json", "npcs"),
        ("locations/location-index.json", "locations"),
        ("items/item-index.json", "items"),
    ]:
        p = ROOT / rel
        if not p.exists():
            continue
        try:
            data = json.loads(read_text(p))
        except Exception:
            continue
        changed = False
        rows = data.get(key, [])
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            art = row.get("art")
            if not isinstance(art, dict):
                continue
            path = art.get("path")
            if not isinstance(path, str) or not path:
                continue
            exists = (ROOT / path).exists()
            current = normalize_art_status(str(art.get("status", "")))
            target = "rendered" if exists else current
            if current != target:
                art["status"] = target
                changed = True
        if changed:
            write_json(p, data)

    for rel in ["canon/image-index.json", "images/image-index.json"]:
        p = ROOT / rel
        if not p.exists():
            continue
        try:
            data = json.loads(read_text(p))
        except Exception:
            continue
        changed = False
        rows = data.get("images", [])
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            path = row.get("path")
            if not isinstance(path, str) or not path:
                continue
            exists = (ROOT / path).exists()
            current = normalize_art_status(str(row.get("status", "")))
            target = "rendered" if exists else current
            if current != target:
                row["status"] = target
                changed = True
        if changed:
            write_json(p, data)


def reset_dice_log() -> None:
    write_text(CANON / "dice-log.md", "")


def mark_session_start(time_data: dict[str, Any], selection: SessionSelection) -> None:
    # Top-level session semantics (authoritative lifecycle fields).
    if "last_finalized_session_number" not in time_data:
        legacy_num = time_data.get("session_number")
        if isinstance(legacy_num, int):
            time_data["last_finalized_session_number"] = legacy_num
        else:
            time_data["last_finalized_session_number"] = 0
    time_data["active_session_number"] = selection.number
    time_data["session_status"] = "active"
    time_data["last_updated_utc"] = selection.timestamp

    runtime = time_data.setdefault("runtime", {})
    if not isinstance(runtime, dict):
        runtime = {}
        time_data["runtime"] = runtime

    prev_active_num = runtime.get("active_session_number")
    prev_active_file = runtime.get("active_session_file")
    existing_started = runtime.get("session_started_at")

    runtime["active_session_number"] = selection.number
    runtime["active_session_file"] = selection.path.name
    runtime["session_status"] = "active"
    runtime["last_updated_utc"] = selection.timestamp

    active_matches = prev_active_num == selection.number and prev_active_file == selection.path.name
    if selection.created or not existing_started or not active_matches:
        runtime["session_started_at"] = selection.timestamp


def count_open_threads(open_threads_text: str) -> int:
    return len(re.findall(r"(?m)^\s*-\s+", open_threads_text))


def validate_core_canon() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], str, str]:
    char = read_json(CANON / "character.json")
    world = read_json(CANON / "world.json")
    time_data = read_json(CANON / "time.json")
    open_threads = validate_markdown_required(CANON / "open-threads.md")
    timeline = validate_markdown_required(CANON / "timeline.md")

    # Minimal shape checks for summary fields.
    if "level" not in char:
        raise SystemExit("canon/character.json missing required field: level")
    if "location" not in char:
        raise SystemExit("canon/character.json missing required field: location")
    return char, world, time_data, open_threads, timeline


def main() -> None:
    char, world, time_data, open_threads, timeline = validate_core_canon()
    _ = world, timeline  # validated, not otherwise needed here

    selection = ensure_active_session_file()
    ensure_initial_scene_placeholder(selection.path, selection.timestamp)

    art_updated, missing_art = sync_entity_art_statuses()
    update_index_statuses_from_files()

    reset_dice_log()
    mark_session_start(time_data, selection)
    write_json(CANON / "time.json", time_data)

    print(f"Session started: {selection.number:03d}")
    print(f"Location: {char.get('location', 'Unknown')}")
    print(f"Level: {char.get('level', 'Unknown')}")
    print(f"Open threads: {count_open_threads(open_threads)}")
    print(f"Missing art: {missing_art}")


if __name__ == "__main__":
    main()

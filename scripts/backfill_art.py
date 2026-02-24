"""Interrupt-driven art backfill for session entities.

Default mode is list-only (dry run): no clipboard copy, no file changes.

Usage:
    py scripts/backfill_art.py --session 1
    py scripts/backfill_art.py --session 1 --one
    py scripts/backfill_art.py --session 1 --all

Rules:
- Never print prompt text.
- Only call art_copy.py when explicitly requested via --one/--all.
- In --all mode, ask for confirmation per entity before copying.
"""

from __future__ import annotations

import argparse
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

import art_copy

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_STATUSES = {"missing", "suggested", "copied", "rendered", "skipped"}


SESSION_BACKFILL_TARGETS = {
    1: [
        {
            "entity": "garrik",
            "label": "Garrik",
            "expected_path": "npcs/garrik/garrik-portrait.png",
            "must_appear": ["garrik"],
        },
        {
            "entity": "mirelle",
            "label": "Mirelle",
            "expected_path": "npcs/mirelle/mirelle-portrait.png",
            "must_appear": ["mirelle"],
        },
        {
            "entity": "resistance-cellar",
            "label": "Resistance cellar",
            "expected_path": "locations/resistance-cellar/resistance-cellar-view.png",
            "must_appear": ["resistance cellar", "cellar"],
        },
    ]
}


@dataclass
class Suggestion:
    entity_id: str
    label: str
    save_path: str
    session_number: int
    current_status: str


def session_file_for(session_number: int) -> Path:
    return ROOT / "sessions" / f"{session_number:03d}-session.md"


def load_session_text(session_number: int) -> str:
    path = session_file_for(session_number)
    if not path.exists():
        raise SystemExit(f"Session file not found: {path}")
    return path.read_text(encoding="utf-8").lower()


def entity_introduced(session_text: str, phrases: list[str]) -> bool:
    normalized = re.sub(r"\s+", " ", session_text)
    return any(p.lower() in normalized for p in phrases)


def normalize_entity_layout() -> list[str]:
    moved: list[str] = []
    for folder_name in ("npcs", "locations", "items"):
        folder = ROOT / folder_name
        if not folder.exists():
            continue
        for md_file in sorted(folder.glob("*.md")):
            entity_id = md_file.stem
            target = folder / entity_id / f"{entity_id}.md"
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                continue
            md_file.replace(target)
            moved.append(str(target.relative_to(ROOT)))
    return moved


def find_entity_markdown(entity_id: str) -> Path | None:
    for folder in ("npcs", "locations", "items"):
        nested = ROOT / folder / entity_id / f"{entity_id}.md"
        if nested.exists():
            return nested
        flat = ROOT / folder / f"{entity_id}.md"
        if flat.exists():
            return flat
    return None


def read_entity_art_status(entity_id: str) -> str:
    md_path = find_entity_markdown(entity_id)
    if not md_path:
        return "missing"
    text = md_path.read_text(encoding="utf-8")
    m = re.search(r"(?m)^Status:\s*(.+?)\s*$", text)
    if not m:
        return "missing"
    status = m.group(1).strip()
    return status if status in ALLOWED_STATUSES else status


def set_entity_art_status(entity_id: str, status: str, session_number: int | None = None) -> None:
    spec = art_copy.resolve_art_spec(entity_id)
    art_copy.persist_art_metadata(spec, status, session_number)


def run_art_copy(entity_id: str, session_number: int) -> tuple[bool, str]:
    proc = subprocess.run(
        [
            "py",
            "scripts/art_copy.py",
            "--entity",
            entity_id,
            "--session",
            str(session_number),
            "--quiet",
        ],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if proc.returncode == 0:
        return True, "copied"
    err = (proc.stderr or proc.stdout or "").strip()
    return False, (err.splitlines()[-1] if err else "art_copy_failed")


def build_suggestions(session_number: int) -> list[Suggestion]:
    session_text = load_session_text(session_number)
    targets = SESSION_BACKFILL_TARGETS.get(session_number, [])
    suggestions: list[Suggestion] = []
    for target in targets:
        if not entity_introduced(session_text, target["must_appear"]):
            continue
        entity_id = target["entity"]
        save_path = target["expected_path"]
        current_status = read_entity_art_status(entity_id)
        if current_status == "rendered":
            continue
        if current_status == "skipped":
            continue
        if (ROOT / save_path).exists():
            continue
        suggestions.append(
            Suggestion(
                entity_id=entity_id,
                label=target["label"],
                save_path=save_path,
                session_number=session_number,
                current_status=current_status,
            )
        )
    return suggestions


def print_list_only(suggestions: list[Suggestion]) -> None:
    for s in suggestions:
        print(f"{s.label} -> {s.save_path}")


def process_one(suggestions: list[Suggestion]) -> int:
    if not suggestions:
        print("No art suggestions.")
        return 0
    s = suggestions[0]
    if s.current_status == "missing":
        set_entity_art_status(s.entity_id, "suggested", s.session_number)
    ok, detail = run_art_copy(s.entity_id, s.session_number)
    if not ok:
        print(f"Failed: {s.label} ({detail})")
        return 1
    print(f"{s.label} -> {s.save_path}")
    return 0


def process_all(suggestions: list[Suggestion]) -> int:
    failures = 0
    for s in suggestions:
        if s.current_status == "missing":
            set_entity_art_status(s.entity_id, "suggested", s.session_number)
        resp = input(f"ART SUGGESTION: Generate art for {s.label} now? [y/N] ").strip().lower()
        if not resp.startswith("y"):
            set_entity_art_status(s.entity_id, "skipped", s.session_number)
            continue
        ok, detail = run_art_copy(s.entity_id, s.session_number)
        if ok:
            print(f"{s.label} -> {s.save_path}")
        else:
            failures += 1
            print(f"Failed: {s.label} ({detail})")
    return 1 if failures else 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Interrupt-driven art backfill helper.")
    parser.add_argument("--session", type=int, default=1, help="Session number to backfill (default: 1)")
    parser.add_argument("--one", action="store_true", help="Copy one highest-priority prompt to clipboard")
    parser.add_argument("--all", action="store_true", help="Ask for each suggestion and copy on confirmation")
    parser.add_argument("--interactive", action="store_true", help="Alias for --all")
    args = parser.parse_args()

    mode_flags = sum(bool(x) for x in (args.one, args.all, args.interactive))
    if mode_flags > 1:
        raise SystemExit("Use only one of --one / --all / --interactive.")

    if args.one or args.all or args.interactive:
        normalize_entity_layout()

    suggestions = build_suggestions(args.session)

    if args.one:
        raise SystemExit(process_one(suggestions))
    if args.all or args.interactive:
        raise SystemExit(process_all(suggestions))

    # Default: list-only dry run, no changes.
    print_list_only(suggestions)


if __name__ == "__main__":
    main()

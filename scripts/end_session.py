#!/usr/bin/env python3
"""
End Session helper script - Session Finalization Protocol
Performs append-only operations to finalize the latest session.
Supports deferred logging mode, where the session file may stay sparse until close.
Run from repo root: py scripts/end_session.py
"""
from pathlib import Path
import json
import re
import sys
import argparse
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
SESSIONS = ROOT / 'sessions'
CANON = ROOT / 'canon'
NPCS = ROOT / 'npcs'
LOCATIONS = ROOT / 'locations'
ITEMS = ROOT / 'items'
SCRIPTS = ROOT / 'scripts'


def utc_now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def get_latest_session():
    files = sorted(SESSIONS.glob('*-session.md'))
    if not files:
        return None
    # assume filenames start with numeric prefix; pick last
    files_sorted = sorted(files, key=lambda p: p.name)
    return files_sorted[-1]


def read_json(path: Path):
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path: Path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')


def canonical_entity_files(folder: Path):
    """Return canonical entity markdown files under nested layout folder/<id>/<id>.md."""
    files = []
    for p in sorted(folder.rglob('*.md')):
        if p.parent == folder:
            continue
        rel_parts = p.relative_to(folder).parts
        if len(rel_parts) != 2:
            continue
        if p.stem != p.parent.name:
            continue
        files.append(p)
    return files


def rebuild_index(folder: Path, existing_data: dict | None, key: str):
    existing_data = existing_data or {key: []}
    existing_rows = existing_data.get(key, []) if isinstance(existing_data.get(key, []), list) else []
    existing_by_id = {}
    for row in existing_rows:
        if isinstance(row, dict) and row.get('id'):
            existing_by_id[str(row['id'])] = row

    entries = []
    for p in canonical_entity_files(folder):
        id_ = p.parent.name
        name = None
        try:
            text = p.read_text(encoding='utf-8')
            m = re.search(r'^#\s*(.+)$', text, re.MULTILINE)
            if m:
                name = m.group(1).strip()
        except Exception:
            name = None

        prior = dict(existing_by_id.get(id_, {}))
        prior['id'] = id_
        if name:
            prior['name'] = name
        else:
            prior.setdefault('name', id_)
        prior.setdefault('discovered', True)
        entries.append(prior)
    return {key: entries}


def update_indexes(dry_run=False):
    plans = [
        (NPCS, 'npc-index.json', 'npcs'),
        (LOCATIONS, 'location-index.json', 'locations'),
        (ITEMS, 'item-index.json', 'items'),
    ]
    rebuilt_outputs = []
    removals = []

    for folder, fname, key in plans:
        index_path = folder / fname
        existing = read_json(index_path) or {key: []}
        rebuilt = rebuild_index(folder, existing, key)
        old_ids = {
            str(e.get('id')) for e in (existing.get(key, []) if isinstance(existing.get(key, []), list) else [])
            if isinstance(e, dict) and e.get('id')
        }
        new_ids = {
            str(e.get('id')) for e in rebuilt.get(key, [])
            if isinstance(e, dict) and e.get('id')
        }
        removed = sorted(old_ids - new_ids)
        if removed:
            removals.append((index_path, removed))
        rebuilt_outputs.append((index_path, rebuilt))

    if removals:
        msg_lines = ["Safe mode abort: index rebuild would remove existing entries."]
        for path, ids in removals:
            msg_lines.append(f"- {path.name}: would remove {', '.join(ids)}")
        raise RuntimeError("\n".join(msg_lines))

    if dry_run:
        return rebuilt_outputs

    for index_path, rebuilt in rebuilt_outputs:
        index_path.write_text(json.dumps(rebuilt, indent=2, ensure_ascii=False), encoding='utf-8')
    return rebuilt_outputs


def append_narrative_closure(session_path: Path):
    text = session_path.read_text(encoding='utf-8')
    if '## Narrative Closure' in text:
        return False
    closure = []
    closure.append('\n## Narrative Closure\n')
    closure.append(f"The party takes a quiet moment to close this chapter. Time: {utc_now_iso()}\n")
    closure.append('\nThey secure what they have, tend wounds if any, and plan their next step.\n')
    session_path.write_text(text + '\n' + ''.join(closure), encoding='utf-8')
    return True


def set_session_status_closed(session_path: Path):
    text = session_path.read_text(encoding='utf-8')
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith('Status:'):
            if line == 'Status: CLOSED':
                return False
            lines[i] = 'Status: CLOSED'
            updated = '\n'.join(lines)
            if text.endswith('\n'):
                updated += '\n'
            session_path.write_text(updated, encoding='utf-8')
            return True
    return False


def meaningful_dice_lines(dice_text: str):
    lines = []
    for line in dice_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped == "# Dice Log":
            continue
        if stripped.startswith("(This file is a session scratchpad"):
            continue
        lines.append(stripped)
    return lines


def append_dice_appendix(session_path: Path, dice_text: str):
    lines = meaningful_dice_lines(dice_text)
    if not lines:
        return False
    text = session_path.read_text(encoding='utf-8')
    if '## Dice Appendix' in text:
        return False
    appendix = ['\n## Dice Appendix\n\n']
    appendix.extend(f'- {line}\n' for line in lines)
    session_path.write_text(text.rstrip() + '\n\n' + ''.join(appendix), encoding='utf-8')
    return True


def parse_session_scribe_scenes(session_text: str):
    scenes = []
    current = None

    def finish_scene():
        nonlocal current
        if current is not None:
            scenes.append(current)
            current = None

    for line in session_text.splitlines():
        if re.match(r'^###\s+Scene\s+\d+\s+', line):
            finish_scene()
            m = re.match(r'^###\s+Scene\s+(\d+)\s+', line)
            current = {
                'scene_number': int(m.group(1)) if m else None,
                'header': line.strip(),
                'player_action': None,
                'art_suggestions': None,
                'art_reused': None,
                'mechanical_deltas': None,
                'canon_deltas': None,
                'recap_bullets': [],
            }
            continue

        if current is None:
            continue

        stripped = line.strip()
        if stripped.startswith('## Narrative Closure') or stripped.startswith('## Session Ledger Summary'):
            finish_scene()
            continue
        if stripped.startswith('Player action:'):
            current['player_action'] = stripped.split(':', 1)[1].strip()
        elif stripped.startswith('Art suggestions:'):
            current['art_suggestions'] = stripped.split(':', 1)[1].strip()
        elif stripped.startswith('Art reused:'):
            current['art_reused'] = stripped.split(':', 1)[1].strip()
        elif stripped.startswith('Mechanical deltas:'):
            current['mechanical_deltas'] = stripped.split(':', 1)[1].strip()
        elif stripped.startswith('Canon deltas to apply:'):
            current['canon_deltas'] = stripped.split(':', 1)[1].strip()
        elif stripped.startswith('- '):
            current['recap_bullets'].append(stripped[2:].strip())

    finish_scene()
    return scenes


def split_semicolon_items(value):
    if not value:
        return []
    text = str(value).strip()
    if not text or text.lower() == 'none':
        return []
    parts = []
    buf = []
    depth = 0
    for ch in text:
        if ch == '(':
            depth += 1
            buf.append(ch)
            continue
        if ch == ')':
            if depth > 0:
                depth -= 1
            buf.append(ch)
            continue
        if ch == ';' and depth == 0:
            part = ''.join(buf).strip()
            if part:
                parts.append(part)
            buf = []
            continue
        buf.append(ch)
    tail = ''.join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def collect_canon_intents(scenes):
    intents = {
        'TIMELINE': [],
        'THREAD+': [],
        'THREAD~': [],
        'THREAD-': [],
        'WORLD': [],
        'FACTION': [],
        'BLOODLINE': [],
    }
    ordered_prefixes = ('THREAD+', 'THREAD~', 'THREAD-', 'TIMELINE', 'WORLD', 'FACTION', 'BLOODLINE')
    for scene in scenes:
        for item in split_semicolon_items(scene.get('canon_deltas')):
            matched = False
            for prefix in ordered_prefixes:
                if item.startswith(prefix):
                    payload = item[len(prefix):].strip()
                    if payload:
                        intents[prefix].append(payload)
                    matched = True
                    break
            if not matched:
                intents['TIMELINE'].append(item)
    return intents


def parse_session_number(session_path: Path):
    m = re.match(r'^(\d+)-session\.md$', session_path.name)
    return int(m.group(1)) if m else None


def ensure_line_period(text):
    s = str(text).strip()
    if not s:
        return s
    return s if s.endswith(('.', '!', '?')) else (s + '.')


def extract_deltas_from_session(session_text: str):
    # Look for `Ledger (Scene)` blocks and simple key: value patterns
    deltas = {}
    # HP
    m = re.search(r'HP\s*[:\-]\s*(\d+)', session_text, re.IGNORECASE)
    if m:
        deltas['hp'] = int(m.group(1))
    # gold_sp
    m = re.search(r'(?:gold(?:\s*\(|\s)sp\)?|gold_sp)\s*[:\-]\s*(\d+)', session_text, re.IGNORECASE)
    if m:
        deltas['gold_sp'] = int(m.group(1))
    # inventory: look for a bracketed JSON-like list or lines under an 'Inventory' heading
    m = re.search(r'Inventory\s*[:\-]\s*\[([^\]]+)\]', session_text, re.IGNORECASE)
    if m:
        items_raw = m.group(1)
        # split on commas
        items = [x.strip().strip('"\'') for x in items_raw.split(',')]
        deltas['inventory'] = items
    else:
        # try to find 'inventory' lines: '- item' under a 'Inventory' heading
        m2 = re.search(r'Inventory\s*[:\-]\s*\n((?:[-\*].+\n)+)', session_text, re.IGNORECASE)
        if m2:
            lines = [l.strip()[1:].strip() for l in m2.group(1).splitlines()]
            deltas['inventory'] = lines
    return deltas


def reconcile_character(deltas):
    charp = CANON / 'character.json'
    char = read_json(charp) or {}
    applied = {}
    if 'hp' in deltas:
        char['hp'] = deltas['hp']
        applied['hp'] = deltas['hp']
    if 'gold_sp' in deltas:
        char['gold_sp'] = deltas['gold_sp']
        applied['gold_sp'] = deltas['gold_sp']
    if 'inventory' in deltas:
        # merge unique
        inv = char.get('inventory', [])
        for it in deltas['inventory']:
            if it not in inv:
                inv.append(it)
        char['inventory'] = inv
        applied['inventory'] = deltas['inventory']
    if applied:
        write_json(charp, char)
    return applied


def append_session_ledger_summary(session_path: Path, applied):
    text = session_path.read_text(encoding='utf-8')
    if '## Session Ledger Summary' in text:
        return False
    lines = ['\n## Session Ledger Summary\n']
    if not applied:
        lines.append('\nNo mechanical deltas detected during automatic reconciliation.\n')
    else:
        for k, v in applied.items():
            lines.append(f'- {k}: {v}\n')
    session_path.write_text(text + '\n' + ''.join(lines), encoding='utf-8')
    return True


def append_timeline_entries_from_scribe(session_path: Path, scenes):
    tfile = CANON / 'timeline.md'
    existing = tfile.read_text(encoding='utf-8') if tfile.exists() else '# Timeline\n'
    session_num = parse_session_number(session_path)
    date_str = datetime.now(timezone.utc).date().isoformat()
    intents = collect_canon_intents(scenes)
    added = 0

    lines_to_add = []
    for payload in intents.get('TIMELINE', []):
        line = f"- {date_str}: {ensure_line_period(payload)}"
        if session_num is not None and f"(Session {session_num:03d})" not in line:
            line += f" (Session {session_num:03d})"
        line += "\n"
        if line.strip() not in existing:
            lines_to_add.append(line)

    if not lines_to_add and not intents.get('TIMELINE'):
        last_scene = scenes[-1] if scenes else {}
        fallback = last_scene.get('player_action') or 'Session concluded'
        line = f"- {date_str}: {ensure_line_period(fallback)}"
        if session_num is not None:
            line += f" (Session {session_num:03d})"
        line += "\n"
        if line.strip() not in existing:
            lines_to_add.append(line)

    if lines_to_add:
        existing = existing.rstrip() + "\n\n" + ''.join(lines_to_add)
        tfile.write_text(existing, encoding='utf-8')
        added = len(lines_to_add)
    return added


def apply_open_thread_intents_from_scribe(session_path: Path, scenes):
    ofile = CANON / 'open-threads.md'
    existing = ofile.read_text(encoding='utf-8') if ofile.exists() else '# Open Threads\n'
    session_num = parse_session_number(session_path) or 0
    intents = collect_canon_intents(scenes)

    entries = []
    entries.extend(intents.get('THREAD+', []))
    entries.extend([f"Update: {x}" for x in intents.get('THREAD~', [])])
    entries.extend([f"Resolved: {x}" for x in intents.get('THREAD-', [])])
    if not entries:
        return 0

    section_header = f"## Session {session_num:03d} - Open Threads"
    updated = existing
    if section_header not in updated:
        updated = updated.rstrip() + f"\n\n{section_header}\n\n"

    added = 0
    for entry in entries:
        bullet = f"- {ensure_line_period(entry)}\n"
        if bullet.strip() in updated:
            continue
        updated += bullet
        added += 1

    if added:
        ofile.write_text(updated, encoding='utf-8')
    return added


def verify_integrity():
    problems = []
    # Check indexes reference existing files
    try:
        npc_index = read_json(NPCS / 'npc-index.json') or {'npcs': []}
        for e in npc_index.get('npcs', []):
            eid = e.get('id')
            if not eid:
                continue
            if not (NPCS / str(eid) / f"{eid}.md").exists():
                problems.append(f"Missing NPC file: {eid}/{eid}.md")
    except Exception:
        problems.append('npc-index.json missing or invalid')
    try:
        loc_index = read_json(LOCATIONS / 'location-index.json') or {'locations': []}
        for e in loc_index.get('locations', []):
            eid = e.get('id')
            if not eid:
                continue
            if not (LOCATIONS / str(eid) / f"{eid}.md").exists():
                problems.append(f"Missing location file: {eid}/{eid}.md")
    except Exception:
        problems.append('location-index.json missing or invalid')
    try:
        item_index = read_json(ITEMS / 'item-index.json') or {'items': []}
        for e in item_index.get('items', []):
            eid = e.get('id')
            if not eid:
                continue
            if not (ITEMS / str(eid) / f"{eid}.md").exists():
                problems.append(f"Missing item file: {eid}/{eid}.md")
    except Exception:
        problems.append('item-index.json missing or invalid')
    return problems


def main():
    parser = argparse.ArgumentParser(description='Finalize latest session safely.')
    parser.add_argument('--dry-run', action='store_true', help='Report actions without writing files')
    args = parser.parse_args()

    session_path = get_latest_session()
    if not session_path:
        print('No session files found in sessions/; aborting.')
        return
    print(f'Finalizing session: {session_path.name}')
    if args.dry_run:
        print('Mode: DRY RUN (no files will be written)')

    dice_log = CANON / 'dice-log.md'
    dice_text = dice_log.read_text(encoding='utf-8') if dice_log.exists() else ''

    if args.dry_run:
        print('Narrative closure:', 'would append' if '## Narrative Closure' not in session_path.read_text(encoding='utf-8') else 'already present')
        print('Dice appendix:', 'would append' if meaningful_dice_lines(dice_text) else 'not needed')
    else:
        updated = append_narrative_closure(session_path)
        if updated:
            print('Narrative closure appended.')
        else:
            print('Narrative closure already present.')
        dice_updated = append_dice_appendix(session_path, dice_text)
        if dice_updated:
            print('Dice appendix appended from scratchpad.')
        else:
            print('Dice appendix not needed or already present.')
        status_updated = set_session_status_closed(session_path)
        if status_updated:
            print('Session status set to CLOSED.')
        else:
            print('Session status already CLOSED or missing.')

    text = session_path.read_text(encoding='utf-8')
    scenes = parse_session_scribe_scenes(text)
    if not scenes:
        print('No scene recap blocks found; finalizing sparse session in deferred mode.')
    deltas = extract_deltas_from_session(text)
    applied = {} if args.dry_run else reconcile_character(deltas)
    if args.dry_run and deltas:
        applied = deltas

    # Rebuild indexes from disk (ensure any created files are indexed)
    try:
        update_indexes(dry_run=args.dry_run)
        print('Indexes checked.' if args.dry_run else 'Indexes rebuilt.')
    except RuntimeError as e:
        print(str(e))
        return

    if args.dry_run:
        print('Session ledger summary:', 'would append' if '## Session Ledger Summary' not in text else 'already present')
    else:
        appended = append_session_ledger_summary(session_path, applied)
        if appended:
            print('Session ledger summary appended.')
        else:
            print('Session ledger summary already present.')

    if args.dry_run:
        print('Timeline/Open Threads: would apply parsed scribe canon intents')
    else:
        timeline_added = append_timeline_entries_from_scribe(session_path, scenes)
        thread_added = apply_open_thread_intents_from_scribe(session_path, scenes)
        if timeline_added or thread_added:
            print(f'Timeline/Open Threads updated (timeline +{timeline_added}, threads +{thread_added}).')
        else:
            print('Timeline/Open Threads already up to date (no new parsed intents).')

    problems = verify_integrity()
    if problems:
        print('Integrity problems found:')
        for p in problems:
            print('-', p)
    else:
        print('Integrity verification passed.')

    # clear dice log scratchpad
    if dice_log.exists():
        if args.dry_run:
            print('Dice log: would clear')
        else:
            dice_log.write_text("# Dice Log\n\n(This file is a session scratchpad and resets when `End session` is run.)\n")
            print('Dice log cleared.')

    # snapshot files
    snaps = ROOT / 'snapshots'
    snaps.mkdir(exist_ok=True)
    sessnum = ''.join([c for c in session_path.name if c.isdigit()])
    snapfile = snaps / f'session-{sessnum}-snapshot.json'
    if not snapfile.exists():
        char = read_json(CANON / 'character.json') or {}
        world = read_json(CANON / 'world.json') or {}
        time = read_json(CANON / 'time.json') or {}
        combined = {'character': char, 'world': world, 'time': time}
        if args.dry_run:
            print(f'Snapshot: would write {snapfile.name}')
        else:
            snapfile.write_text(json.dumps(combined, indent=2), encoding='utf-8')
            print(f'Snapshot written to {snapfile.name}')
    else:
        print('Snapshot already exists; not overwritten.')

    # index integrity: remove duplicates
    def dedupe_index(path: Path, key: str):
        data = read_json(path) or {key: []}
        seen = set()
        newlist = []
        for entry in data.get(key, []):
            identifier = entry.get('id')
            if identifier in seen:
                continue
            seen.add(identifier)
            newlist.append(entry)
        data[key] = newlist
        if not args.dry_run:
            write_json(path, data)
    dedupe_index(NPCS / 'npc-index.json', 'npcs')
    dedupe_index(LOCATIONS / 'location-index.json', 'locations')
    dedupe_index(ITEMS / 'item-index.json', 'items')
    print('Indexes deduped.' if not args.dry_run else 'Indexes dedupe: would run')

    # update session lifecycle semantics in time.json (no in-world time advance here)
    timep = CANON / 'time.json'
    time = read_json(timep) or {}
    m = re.match(r'^(\d+)-session\.md$', session_path.name)
    closed_num = int(m.group(1)) if m else time.get('session_number', 0)
    # Legacy field kept for compatibility; treat as last finalized session number.
    time['session_number'] = closed_num
    time['last_finalized_session_number'] = closed_num
    # Chosen semantics: clear active session marker when a session is closed.
    time['active_session_number'] = None
    time['session_status'] = 'closed'
    time['last_updated_utc'] = utc_now_iso()
    runtime = time.get('runtime')
    if isinstance(runtime, dict):
        runtime['session_status'] = 'closed'
        runtime['active_session_number'] = None
        runtime['last_updated_utc'] = time['last_updated_utc']
    if args.dry_run:
        print(
            "time.json: would set "
            f"last_finalized_session_number -> {time['last_finalized_session_number']}, "
            f"active_session_number -> null, session_status -> closed"
        )
    else:
        write_json(timep, time)

    # Readiness output
    char = read_json(CANON / 'character.json') or {}
    npc_index = read_json(NPCS / 'npc-index.json') or {'npcs': []}
    loc_index = read_json(LOCATIONS / 'location-index.json') or {'locations': []}
    open_threads = (CANON / 'open-threads.md').read_text(encoding='utf-8') if (CANON / 'open-threads.md').exists() else ''

    print('\n=== Readiness Summary ===')
    print('Vaelor state:')
    print('-', 'HP:', char.get('hp'))
    print('-', "gold_sp:", char.get('gold_sp'))
    print('-', 'inventory:', ', '.join(char.get('inventory', [])))
    print('-', 'location:', char.get('location'))
    print('\nKnown NPCs:', ', '.join([e['name'] for e in npc_index.get('npcs', [])]))
    print('Known Locations:', ', '.join([e['name'] for e in loc_index.get('locations', [])]))
    print('\nOpen threads:')
    print(open_threads[:1000])

    print('\nSession finalization complete.' if not args.dry_run else '\nDry-run finalization check complete.')

if __name__ == '__main__':
    main()

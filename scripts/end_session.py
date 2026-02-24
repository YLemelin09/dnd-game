#!/usr/bin/env python3
"""
End Session helper script - Session Finalization Protocol
Performs append-only operations to finalize the latest session.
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


def append_timeline_entry(session_path: Path):
    tfile = CANON / 'timeline.md'
    sess_name = session_path.name
    text = session_path.read_text(encoding='utf-8')
    # extract first non-empty paragraph as summary
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
    summary = paragraphs[0][:200] if paragraphs else 'Session concluded.'
    entry = f"\n- {datetime.now(timezone.utc).date().isoformat()}: {sess_name} — {summary}\n"
    if not tfile.exists():
        tfile.write_text('# Timeline\n' + entry, encoding='utf-8')
    else:
        tfile.write_text(tfile.read_text(encoding='utf-8') + entry, encoding='utf-8')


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

    if args.dry_run:
        print('Narrative closure:', 'would append' if '## Narrative Closure' not in session_path.read_text(encoding='utf-8') else 'already present')
    else:
        updated = append_narrative_closure(session_path)
        if updated:
            print('Narrative closure appended.')
        else:
            print('Narrative closure already present.')

    text = session_path.read_text(encoding='utf-8')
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
        print('Timeline: would append entry')
    else:
        append_timeline_entry(session_path)
        print('Timeline updated.')

    problems = verify_integrity()
    if problems:
        print('Integrity problems found:')
        for p in problems:
            print('-', p)
    else:
        print('Integrity verification passed.')

    # clear dice log scratchpad
    dice_log = CANON / 'dice-log.md'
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

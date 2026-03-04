"""Generate and copy image prompts, then persist art metadata.

Primary workflow (no prompt text printed):
    py scripts/art_copy.py --entity garrik
    py scripts/art_copy.py --entity encounter:ruined-keep/ambush-north --type map-hex
    py scripts/art_copy.py --entity monster:ghoul-pack --type monster

The script will:
1. Infer entity type/path from local campaign files.
2. Generate a prompt internally.
3. Copy it to the clipboard.
4. Update entity markdown + indexes + canon image index immediately.

Legacy stdin / --prompt-file usage is still supported for manual cases.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
TODAY = "2026-02-24"
ALLOWED_ART_STATUSES = {"missing", "suggested", "copied", "rendered", "skipped"}


@dataclass
class ArtSpec:
    entity_key: str
    entity_id: str
    kind: str
    label: str
    file_path: str
    file_name: str
    size: str
    image_id: str
    markdown_path: Path | None = None
    index_path: Path | None = None
    index_key: str | None = None
    art_field_label: str = "Image"
    prompt_context: str = ""
    location_id: str | None = None


def copy_to_clipboard(text: str) -> bool:
    try:
        subprocess.run(["clip.exe"], input=text.encode("utf-8"), check=True)
        return True
    except Exception:
        return False


def read_clipboard_text() -> str:
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        return proc.stdout.decode("utf-8", errors="ignore")
    except Exception:
        return ""


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def load_json_with_trailing_tolerance(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return json.loads(json.dumps(default))
    raw = path.read_text(encoding="utf-8")
    decoder = json.JSONDecoder()
    try:
        obj, _ = decoder.raw_decode(raw)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    return json.loads(json.dumps(default))


def write_json(path: Path, data: dict[str, Any]) -> None:
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def slug_to_title(slug: str) -> str:
    return slug.replace("-", " ").title()


def parse_heading(md: str, fallback: str) -> str:
    m = re.search(r"^#\s+(.+)$", md, re.MULTILINE)
    return m.group(1).strip() if m else fallback


def collect_prompt_context(md: str) -> str:
    snippets: list[str] = []
    for label in ("Role", "Description", "Relevance", "Current status"):
        m = re.search(rf"^{re.escape(label)}:\s*(.+)$", md, re.MULTILINE)
        if m:
            snippets.append(m.group(1).strip())
    bullet_lines = re.findall(r"(?m)^-\s+(.+)$", md)
    if bullet_lines:
        snippets.extend(bullet_lines[:4])
    if not snippets:
        plain = re.sub(r"(?m)^#.*$", "", md)
        plain = re.sub(r"(?m)^##.*$", "", plain)
        plain = " ".join(plain.split())
        if plain:
            snippets.append(plain[:300])
    joined = "; ".join(s for s in snippets if s)
    return joined[:500]


def normalize_entity_markdown_location(folder_name: str, entity_id: str) -> Path:
    flat_path = ROOT / folder_name / f"{entity_id}.md"
    nested_path = ROOT / folder_name / entity_id / f"{entity_id}.md"
    if flat_path.exists() and not nested_path.exists():
        nested_path.parent.mkdir(parents=True, exist_ok=True)
        flat_path.replace(nested_path)
    if nested_path.exists():
        return nested_path
    return flat_path


def detect_regular_entity(entity_id: str) -> ArtSpec | None:
    candidates = [
        ("npc", "npcs", ROOT / "npcs" / "npc-index.json", "npcs"),
        ("location", "locations", ROOT / "locations" / "location-index.json", "locations"),
        ("item", "items", ROOT / "items" / "item-index.json", "items"),
    ]
    for kind, folder_name, idx_path, idx_key in candidates:
        md_path = normalize_entity_markdown_location(folder_name, entity_id)
        if not md_path.exists():
            continue
        md = load_text(md_path)
        label = parse_heading(md, slug_to_title(entity_id))
        context = collect_prompt_context(md)
        if kind == "npc":
            file_name = f"{entity_id}-portrait.png"
            file_path = f"npcs/{entity_id}/{file_name}"
            image_id = f"img-{entity_id}-portrait"
            size = "1024x1024"
            art_field_label = "Portrait"
        elif kind == "location":
            file_name = f"{entity_id}-view.png"
            file_path = f"locations/{entity_id}/{file_name}"
            image_id = f"img-{entity_id}-view"
            size = "1536x1024"
            art_field_label = "View"
        else:
            file_name = f"{entity_id}.png"
            file_path = f"items/{entity_id}/{file_name}"
            image_id = f"img-{entity_id}"
            size = "1024x1024"
            art_field_label = "Image"
        return ArtSpec(
            entity_key=entity_id,
            entity_id=entity_id,
            kind=kind,
            label=label,
            file_path=file_path,
            file_name=file_name,
            size=size,
            image_id=image_id,
            markdown_path=md_path,
            index_path=idx_path,
            index_key=idx_key,
            art_field_label=art_field_label,
            prompt_context=context,
        )
    return None


def detect_special_entity(entity: str) -> ArtSpec | None:
    if entity.startswith("bloodline:"):
        event_id = entity.split(":", 1)[1].strip()
        if not event_id:
            return None
        return ArtSpec(
            entity_key=entity,
            entity_id=event_id,
            kind="bloodline",
            label=f"Bloodline manifestation ({slug_to_title(event_id)})",
            file_path=f"images/bloodline/{event_id}.png",
            file_name=f"{event_id}.png",
            size="1024x1024",
            image_id=f"img-{event_id}",
            art_field_label="Manifestation",
            prompt_context="A supernatural bloodline manifestation in a dark fantasy RPG scene.",
        )
    if entity.startswith("encounter:"):
        rest = entity.split(":", 1)[1].strip()
        if "/" not in rest:
            return None
        location_id, encounter_id = rest.split("/", 1)
        location_id = location_id.strip()
        encounter_id = encounter_id.strip()
        if not location_id or not encounter_id:
            return None
        return ArtSpec(
            entity_key=entity,
            entity_id=encounter_id,
            kind="encounter",
            label=f"Encounter {slug_to_title(encounter_id)}",
            file_path=f"locations/{location_id}/encounters/{encounter_id}.png",
            file_name=f"{encounter_id}.png",
            size="1536x1024",
            image_id=f"img-{location_id}-{encounter_id}",
            art_field_label="Image",
            prompt_context=f"Combat encounter with unique enemies at {slug_to_title(location_id)}.",
            location_id=location_id,
        )
    if entity.startswith("monster:"):
        monster_id = entity.split(":", 1)[1].strip()
        if not monster_id:
            return None
        return ArtSpec(
            entity_key=entity,
            entity_id=monster_id,
            kind="monster",
            label=f"Monster {slug_to_title(monster_id)}",
            file_path=f"monsters/{monster_id}/{monster_id}.png",
            file_name=f"{monster_id}.png",
            size="1024x1024",
            image_id=f"img-monster-{monster_id}",
            art_field_label="Render",
            prompt_context=f"Monster or enemy group render for {slug_to_title(monster_id)} in a dark fantasy RPG.",
        )
    return None


def apply_type_override(spec: ArtSpec, art_type: str | None) -> ArtSpec:
    if not art_type:
        return spec
    if art_type == "portrait":
        if spec.kind != "npc":
            raise SystemExit("--type portrait is only valid for NPC entities.")
        return spec
    if art_type == "location-view":
        if spec.kind != "location":
            raise SystemExit("--type location-view is only valid for location entities.")
        return spec
    if art_type == "monster":
        if spec.kind != "monster":
            raise SystemExit("--type monster is only valid with entity form monster:<monster-id>.")
        return spec
    if art_type == "map-hex":
        if spec.kind != "encounter":
            raise SystemExit("--type map-hex is only valid with entity form encounter:<location-id>/<encounter-id>.")
        spec.kind = "encounter-map-hex"
        spec.file_name = f"{spec.entity_id}-map-hex.png"
        spec.file_path = f"encounters/{spec.entity_id}/{spec.file_name}"
        spec.size = "1536x1536"
        spec.image_id = f"img-{spec.entity_id}-map-hex"
        spec.art_field_label = "Map"
        spec.prompt_context = (
            f"Top-down tactical battle map at {slug_to_title(spec.location_id or 'unknown location')}; "
            "clear terrain features and movement lanes with visible hex overlay."
        )
        return spec
    raise SystemExit(f"Unsupported --type value: {art_type}")


def resolve_art_spec(entity: str, art_type: str | None = None) -> ArtSpec:
    special = detect_special_entity(entity)
    if special:
        return apply_type_override(special, art_type)
    regular = detect_regular_entity(entity)
    if regular:
        return apply_type_override(regular, art_type)
    raise SystemExit(
        f"Could not resolve entity '{entity}'. Use an existing npc/location/item id or "
        "special forms bloodline:<event-id> / encounter:<location-id>/<encounter-id> / monster:<monster-id>."
    )


def generate_internal_prompt(spec: ArtSpec) -> str:
    base_style = (
        "dark fantasy tabletop RPG concept art, cinematic lighting, grounded detail, "
        "dramatic atmosphere, no text, no watermark"
    )
    if spec.kind == "npc":
        return (
            f"Portrait of {spec.label}. {spec.prompt_context}. Bust or waist-up composition, expressive face, "
            f"period-appropriate clothing, {base_style}."
        ).strip()
    if spec.kind == "location":
        return (
            f"Establishing view of {spec.label}. {spec.prompt_context}. Show architecture and mood clearly, "
            f"environmental storytelling, wide composition, {base_style}."
        ).strip()
    if spec.kind == "item":
        return (
            f"Hero prop illustration of {spec.label}. {spec.prompt_context}. Isolated focus with subtle ambient setting, "
            f"{base_style}."
        ).strip()
    if spec.kind == "bloodline":
        return (
            f"Supernatural bloodline manifestation: {spec.label}. {spec.prompt_context}. Emphasize eerie magical energy, "
            f"{base_style}."
        ).strip()
    if spec.kind == "monster":
        return (
            f"Monster or enemy group render for {spec.label}. {spec.prompt_context}. Readable silhouette and anatomy, "
            f"{base_style}."
        ).strip()
    if spec.kind == "encounter-map-hex":
        return (
            f"Top-down tactical battle map for {spec.label}. {spec.prompt_context}. Playable layout, clear terrain contrast, "
            "hex overlay visible, no labels, no text, no UI."
        ).strip()
    return (
        f"Combat encounter scene for {spec.label}. {spec.prompt_context}. Show unique enemies and tactical environment, "
        f"{base_style}."
    ).strip()


def build_clipboard_payload(
    prompt: str,
    label: str | None,
    file_path: str | None,
    size: str | None,
    entity: str | None,
) -> str:
    header_lines: list[str] = []
    if entity:
        header_lines.append(f"Entity: {entity}")
    if label:
        header_lines.append(f"Label: {label}")
    if size:
        header_lines.append(f"Size: {size}")
    if file_path:
        header_lines.append(f"Output file: {file_path}")
    header = ("\n".join(header_lines) + "\n\n") if header_lines else ""
    return header + prompt


def replace_or_append_art_section(md_text: str, spec: ArtSpec, status: str) -> str:
    if status not in ALLOWED_ART_STATUSES:
        raise ValueError(f"Unsupported art status: {status}")
    md_text = re.sub(r"(?ms)^## Images\s*\n.*?(?=^\#\# |\Z)", "", md_text).rstrip() + "\n"
    art_block = (
        "## Art\n\n"
        f"{spec.art_field_label}: {spec.file_name}\n"
        f"Path: {spec.file_path}\n"
        f"Status: {status}\n"
    )
    if re.search(r"(?m)^## Art\s*$", md_text):
        return re.sub(r"(?ms)^## Art\s*\n.*?(?=^\#\# |\Z)", art_block + "\n", md_text)
    return md_text.rstrip() + "\n\n" + art_block + "\n"


def update_entity_markdown(spec: ArtSpec, status: str) -> None:
    if not spec.markdown_path or not spec.markdown_path.exists():
        return
    md = load_text(spec.markdown_path)
    new_md = replace_or_append_art_section(md, spec, status)
    if new_md != md:
        write_text(spec.markdown_path, new_md)


def ensure_index_art(spec: ArtSpec, status: str) -> None:
    if not spec.index_path or not spec.index_key:
        return
    data = load_json_with_trailing_tolerance(spec.index_path, {spec.index_key: []})
    rows = data.setdefault(spec.index_key, [])
    if not isinstance(rows, list):
        rows = []
        data[spec.index_key] = rows
    target = None
    for row in rows:
        if isinstance(row, dict) and row.get("id") == spec.entity_id:
            target = row
            break
    if target is None:
        target = {"id": spec.entity_id, "name": spec.label, "discovered": True}
        rows.append(target)
    target["art"] = {
        "image_id": spec.image_id,
        "path": spec.file_path,
        "status": status,
    }
    write_json(spec.index_path, data)


def upsert_image_entry(index_path: Path, spec: ArtSpec, status: str, session: int | None) -> None:
    data = load_json_with_trailing_tolerance(index_path, {"images": []})
    rows = data.setdefault("images", [])
    if not isinstance(rows, list):
        rows = []
        data["images"] = rows
    target = None
    for row in rows:
        if not isinstance(row, dict):
            continue
        if row.get("id") == spec.image_id:
            target = row
            break
        if row.get("entity") == spec.entity_key:
            target = row
            break
        if row.get("owner_id") == spec.entity_id:
            target = row
            break
    if target is None:
        target = {}
        rows.append(target)

    target.clear()
    target.update(
        {
            "id": spec.image_id,
            "entity": spec.entity_key,
            "path": spec.file_path,
            "status": status,
            "kind": spec.kind,
            "updated_at": TODAY,
        }
    )
    if session is not None:
        target["session"] = session
    write_json(index_path, data)


def mirror_image_index_from_canon() -> None:
    canon_index_path = ROOT / "canon" / "image-index.json"
    mirror_index_path = ROOT / "images" / "image-index.json"
    canon_data = load_json_with_trailing_tolerance(canon_index_path, {"images": []})
    write_json(canon_index_path, canon_data)
    write_json(mirror_index_path, canon_data)


def update_canon_timeline(spec: ArtSpec, status: str, session: int | None) -> None:
    path = ROOT / "canon" / "timeline.md"
    if not path.exists():
        return
    text = load_text(path)
    if spec.image_id in text:
        return
    session_note = f" (Session {session:03d})" if session else ""
    line = (
        f"- {TODAY}: Art prompt copied for {spec.label} -> `{spec.file_path}` "
        f"[{status}] ({spec.image_id}){session_note}.\n"
    )
    write_text(path, text.rstrip() + "\n\n" + line)


def update_open_threads(spec: ArtSpec, status: str) -> None:
    path = ROOT / "canon" / "open-threads.md"
    if not path.exists():
        return
    text = load_text(path)
    if spec.image_id in text:
        return
    section = "## Image Generation"
    bullet = f"- Render `{spec.file_path}` for {spec.label} ({spec.image_id}); status: {status}.\n"
    if section not in text:
        text = text.rstrip() + "\n\n" + section + "\n\n" + bullet
    else:
        text = text.rstrip() + "\n" + bullet
    write_text(path, text)


def update_world_json(spec: ArtSpec, status: str) -> None:
    path = ROOT / "canon" / "world.json"
    if not path.exists():
        return
    data = load_json_with_trailing_tolerance(path, {})
    art_pipeline = data.setdefault("art_pipeline", {})
    art_pipeline["immediate_generation"] = True
    art_pipeline["queue_mode"] = "disabled"
    recent = art_pipeline.setdefault("recent_prompt_copies", [])
    if not isinstance(recent, list):
        recent = []
    recent = [r for r in recent if not (isinstance(r, dict) and r.get("image_id") == spec.image_id)]
    recent.append(
        {
            "image_id": spec.image_id,
            "entity": spec.entity_key,
            "path": spec.file_path,
            "status": status,
            "updated_at": TODAY,
        }
    )
    art_pipeline["recent_prompt_copies"] = recent[-20:]
    write_json(path, data)


def persist_art_metadata(spec: ArtSpec, status: str, session: int | None) -> None:
    if status not in ALLOWED_ART_STATUSES:
        raise ValueError(f"Unsupported art status: {status}")
    (ROOT / spec.file_path).parent.mkdir(parents=True, exist_ok=True)
    update_entity_markdown(spec, status)
    ensure_index_art(spec, status)
    upsert_image_entry(ROOT / "canon" / "image-index.json", spec, status, session)
    mirror_image_index_from_canon()
    update_world_json(spec, status)
    update_canon_timeline(spec, status, session)
    update_open_threads(spec, status)


def read_prompt_from_args(args: argparse.Namespace) -> str:
    if args.prompt_file:
        try:
            return Path(args.prompt_file).read_text(encoding="utf-8")
        except FileNotFoundError:
            raise SystemExit(f"Prompt file {args.prompt_file} not found.")
    return sys.stdin.read()


def main() -> None:
    parser = argparse.ArgumentParser(description="Copy an art-generation prompt to the clipboard.")
    parser.add_argument(
        "--entity",
        help=(
            "Entity id (npc/location/item) or special form: "
            "bloodline:<id>, encounter:<location>/<id>"
        ),
    )
    parser.add_argument("--label", help="Entity label associated with the prompt")
    parser.add_argument(
        "--type",
        choices=["portrait", "location-view", "map-hex", "monster"],
        help="Art output type override for compatible entities.",
    )
    parser.add_argument("--file-path", help="Expected output file path")
    parser.add_argument("--size", help="Suggested image size")
    parser.add_argument("--session", type=int, help="Session number for canon metadata")
    parser.add_argument("--quiet", action="store_true", help="Suppress normal status output")
    parser.add_argument("--prompt-file", help="Path to a file containing prompt text (legacy/manual mode)")
    args = parser.parse_args()

    spec: ArtSpec | None = None
    if args.entity:
        spec = resolve_art_spec(args.entity, args.type)
        args.label = args.label or spec.label
        args.file_path = args.file_path or spec.file_path
        args.size = args.size or spec.size

    if args.prompt_file or (not args.entity):
        prompt = read_prompt_from_args(args)
    else:
        prompt = generate_internal_prompt(spec)  # type: ignore[arg-type]

    if not prompt.strip():
        raise SystemExit("No prompt text provided.")

    payload = build_clipboard_payload(prompt, args.label, args.file_path, args.size, args.entity)
    success = copy_to_clipboard(payload)
    verified = False
    if success:
        cb_text = read_clipboard_text()
        if args.label and args.label in cb_text:
            verified = True
        else:
            snippet = prompt.strip()[:40]
            if snippet and snippet in cb_text:
                verified = True

    if not verified:
        fallback = ROOT / "scripts" / ".last_art_prompt.txt"
        try:
            write_text(fallback, payload)
        except Exception:
            if not args.quiet:
                print(f"Clipboard copy failed; could not write fallback to {fallback}")
            raise SystemExit(1)
        if not args.quiet:
            print(f"Clipboard copy failed; prompt saved to {fallback}")
        raise SystemExit(1)

    if spec:
        final_status = "rendered" if (ROOT / spec.file_path).exists() else "copied"
        persist_art_metadata(spec, final_status, args.session)

    if not args.quiet:
        print("Copied prompt to clipboard")
        if args.entity:
            print(f"Entity: {args.entity}")
        if args.file_path:
            print(f"Save as: {args.file_path}")
        if args.size:
            print(f"Size: {args.size}")


if __name__ == "__main__":
    main()

"""Mark suggested/copied art as rendered when image files exist.

Supports the current entity-local `## Art` format:

## Art
Path: npcs/garrik/garrik-portrait.png
Status: copied
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTITY_DIRS = [ROOT / "npcs", ROOT / "locations", ROOT / "items"]
CANON_IMAGE_INDEX = ROOT / "canon" / "image-index.json"
MIRROR_IMAGE_INDEX = ROOT / "images" / "image-index.json"


def update_art_section_if_rendered(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if "## Art" not in text:
        return False

    m_path = re.search(r"(?m)^Path:\s*(.+?)\s*$", text)
    m_status = re.search(r"(?m)^Status:\s*(.+?)\s*$", text)
    if not m_path or not m_status:
        return False

    art_path = (ROOT / m_path.group(1).strip()).resolve()
    status = m_status.group(1).strip()
    if status not in {"suggested", "copied", "prompt_copied", "pending"}:
        return False
    if not art_path.exists():
        return False

    new_text = re.sub(r"(?m)^Status:\s*.+$", "Status: rendered", text, count=1)
    if new_text == text:
        return False
    path.write_text(new_text, encoding="utf-8")
    return True


def mirror_image_index_from_canon() -> bool:
    if not CANON_IMAGE_INDEX.exists():
        return False
    MIRROR_IMAGE_INDEX.parent.mkdir(parents=True, exist_ok=True)
    MIRROR_IMAGE_INDEX.write_text(CANON_IMAGE_INDEX.read_text(encoding="utf-8"), encoding="utf-8")
    return True


def main() -> None:
    changed = 0
    for folder in ENTITY_DIRS:
        if not folder.exists():
            continue
        for md_file in sorted(folder.rglob("*.md")):
            if update_art_section_if_rendered(md_file):
                changed += 1
                print(f"Marked rendered: {md_file.relative_to(ROOT)}")
    mirror_image_index_from_canon()
    print(f"Art synchronization complete. updated={changed}")


if __name__ == "__main__":
    main()

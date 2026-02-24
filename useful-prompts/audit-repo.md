CAMPAIGN HEALTH AUDIT (produce a single report)

Goal: verify repo integrity after recent changes. Do not change story content unless a file is invalid (JSON parse error) or a path is broken. If fixes are needed, propose them in one batch with minimal diffs.

A) Inventory & structure
- Print a tree (depth 3) of:
  canon/, sessions/, npcs/, locations/, items/, rules/, scripts/, agents/, commands/
- Verify entity folder convention:
  npcs/<id>/<id>.md
  locations/<id>/<id>.md
  items/<id>/<id>.md
- Verify there are no “flat” stray entity md files left under npcs/, locations/, items/

B) JSON validity
Validate these parse cleanly:
- canon/character.json
- canon/world.json
- canon/systems.json
- canon/time.json
- canon/image-index.json (if used)
- images/image-index.json (if still present)
- npcs/npc-index.json, locations/location-index.json, items/item-index.json
If any fail: fix only escaping/formatting (e.g., backslashes), do not change meaning.

C) Session continuity
- Identify latest session file (highest numeric prefix)
- Ensure sessions are chronological (oldest top, newest bottom) for each session file
- Ensure end_session.py did not write reversed logs
- Check that session references to NPCs/locations/items exist as files

D) Canon consistency
- Cross-check character.location refers to an existing location id/file
- Cross-check NPC ids mentioned in open-threads/timeline are present in npc-index + folders
- Ensure no duplicate IDs across npc/location/item indexes

E) Image system integrity (interrupt-driven)
- Confirm rules/images.md + agents enforce “ART SUGGESTION + explicit acceptance”
- Confirm no scripts auto-run art_copy without user trigger flags (--one/--all/explicit command)
- Scan all entity md files for ## Art status:
  Count suggested / copied / rendered / skipped
- For copied/rendered: verify referenced PNG exists at expected path
- Run a “sync” dry-run: report what would flip to rendered if files exist (no changes)

F) Commands & scripts wiring
- commands/commands.md: list supported commands and what scripts they run
- Ensure begin/end session lifecycle is coherent:
  - If begin_session.py does not exist, report it as missing and recommend creation
- Verify validator.md/validate.md instructions match current file structure

G) Output format (keep it short)
Return a single “Campaign Health Report” with:
- ✅ Passed checks
- ⚠️ Issues found (with file paths)
- 🔧 Suggested fixes (one batch)
- Next recommended action (1–3 bullets)
Do not narrate the game. Do not alter story content.
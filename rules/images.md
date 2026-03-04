# Image Rules & Storage

Images are suggested in real time for asset-worthy recurring story assets and tactical encounter assets, but prompt copying is interrupt-driven and requires explicit user action.

Index authority:
- `canon/image-index.json` is the single source of truth for image index state.
- `images/image-index.json` is a derived mirror generated from canon.
- `art_sync.py` mirrors `canon/image-index.json` into `images/image-index.json`.

## Automatic Trigger Rules
Create an art suggestion only when the asset is asset-worthy and missing (unless the user explicitly asks for art):
- NPC: recurring/plot-relevant/companion/faction leader OR explicitly marked IMPORTANT
- Location: hub/dungeon/lair/landmark/repeat-visit OR explicitly marked IMPORTANT
- Item: artifact/key/cursed/faction token/bloodline relic OR explicitly marked IMPORTANT
- Encounter tactical asset: if combat is about to happen, create an encounter map (top-down with HEX overlay) if missing
- Encounter enemy render: only if unique/special OR no existing asset for that monster type
- Bloodline manifestations
- Any moment flagged as visually important by Narrative Director and approved by Canon Keeper as asset-worthy

Do not prompt for one-off generic NPCs/locations (random merchant/guard/tavern keeper) unless the user asks.

## Reuse Before Generate (Binding)
Before any `ART SUGGESTION`:
- Check entity `## Art` status and PNG existence
- Check `canon/image-index.json` for a matching asset
- If an existing asset is found, do not prompt; reference it in narration and log `Art reused: <path>` in the session
- Always reuse existing assets when available (no cooldown needed)

## Mandatory Storage Paths
Store images alongside their entities when appropriate (and use dedicated roots for encounter/monster tactical assets):
- NPC: `npcs/{npc-id}/{npc-id}-portrait.png`
- Location: `locations/{location-id}/{location-id}-view.png`
- Item: `items/{item-id}/{item-id}.png`
- Encounter map (preferred): `encounters/{encounter-id}/{encounter-id}-map-hex.png`
- Monster / group render (preferred): `monsters/{monster-id}/{monster-id}.png`
- Encounter map (fallback if dedicated root is not used): `locations/{location-id}/encounters/{encounter-id}-map-hex.png`
- Encounter scene render (optional legacy): `locations/{location-id}/encounters/{encounter-id}.png`
- Bloodline / special: `images/bloodline/{event-id}.png`

## Image Types & Naming Conventions
Supported image types for real-time prompt copy:
- `portrait` -> NPC portrait (`{npc-id}-portrait.png`)
- `location-view` -> location establishing view (`{location-id}-view.png`)
- `map-hex` -> encounter tactical map, top-down with HEX overlay (`{encounter-id}-map-hex.png`)
- `monster` -> monster/group render (`{monster-id}.png`)

## Prompt Templates (Internal, Do Not Print)
- `portrait`: character portrait, readable face/silhouette, gear/clothing, dark fantasy RPG concept art.
- `location-view`: wide establishing environment shot, architecture/terrain mood, environmental storytelling.
- `map-hex`: top-down tactical battle map, playable layout, clear terrain features, HEX overlay visible, no labels/text.
- `monster`: monster or enemy group render, readable anatomy/silhouette, dark fantasy RPG style, no text.

## Prompt Handling (Interrupt-Driven)
When an image candidate appears during gameplay:
1. Narrative Director asks Canon Keeper to confirm asset-worthiness and check reuse.
2. If a reusable asset exists, do not prompt; reuse it in narration and log the reference.
3. If asset-worthy and missing, ensure entity metadata exists and set/request art status `suggested`.
4. Show an `ART SUGGESTION` message (no prompt text).
5. Only if the user accepts, run `py scripts/art_copy.py --entity "{entity-id}" --type "{portrait|location-view|map-hex|monster}"` when applicable.
6. If `art_copy.py` succeeds, set status to `copied` (or `rendered` if the image file already exists).
7. Do not queue prompts or dump prompt text.

## Persistence Requirements
After suggestion / prompt copy / image generation, update:
- Entity markdown `## Art` section with file reference and status (`suggested`, `copied`, `rendered`, or `skipped`)
- Relevant local index (`npc-index.json`, `location-index.json`, `item-index.json`)
- `canon/image-index.json`
- `canon/world.json`, `canon/timeline.md`, `canon/open-threads.md` when relevant
- Session log (Session Scribe): `Art suggestions:` accepted/skipped and `Art reused:` references with paths

# Image Rules & Storage

Images are suggested contextually when visually important entities first appear, but prompt copying is interrupt-driven and requires explicit user action.

## Automatic Trigger Rules
Create an art suggestion on first appearance of:
- Named NPCs
- New locations
- Major encounters
- Important items
- Bloodline manifestations
- Combat encounters with unique enemies
- Any moment flagged as visually important by Narrative Director

Do not generate images for trivial or generic elements.

## Mandatory Storage Paths
Store images alongside their entities (not in a central image output folder):
- NPC: `npcs/{npc-id}/{npc-id}-portrait.png`
- Location: `locations/{location-id}/{location-id}-view.png`
- Item: `items/{item-id}/{item-id}.png`
- Encounter: `locations/{location-id}/encounters/{encounter-id}.png`
- Bloodline / special: `images/bloodline/{event-id}.png`

## Prompt Handling (Interrupt-Driven)
When an image is required:
1. Create the entity file and update indexes.
2. Set art status to `suggested`.
3. Show an `ART SUGGESTION` message (no prompt text).
4. Only if the user accepts, run `py scripts/art_copy.py --entity "{entity-id}"`.
5. If `art_copy.py` succeeds, set status to `copied` (or `rendered` if the image file already exists).
6. Do not queue prompts.

## Persistence Requirements
After suggestion / prompt copy / image generation, update:
- Entity markdown `## Art` section with file reference and status (`suggested`, `copied`, `rendered`, or `skipped`)
- Relevant local index (`npc-index.json`, `location-index.json`, `item-index.json`)
- `canon/image-index.json`
- `canon/world.json`, `canon/timeline.md`, `canon/open-threads.md` when relevant

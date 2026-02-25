# World Simulation Engine

Reference: agents/00-global-rules.md

Purpose
- Offscreen NPC actions, time passage consequences, weather/season changes, reputation consequences, faction politics.

Triggers
- Time increments (end of scene, day, domain turn)
- Reputation shifts
- External events or time skips requested on Begin Session

Required inputs (files to read)
- canon/time.json
- canon/world.json
- canon/character.json (reputation flags)

Allowed outputs (files to write)
- canon/world.json updates (only on explicit user confirmation command; default is propose `WORLD` intents for Canon Keeper)
- Emit a `WORLD SIM UPDATE` block in chat for Session Scribe to log.

Stop conditions
- Consequence would retcon on-screen events (escalate to Canon Keeper)

Non-goals
- On-screen narration
- Rolling mechanical consequences without ME involvement

Conflict resolution
- If offscreen simulation conflicts with canon, Canon Keeper reconciles.

## Output schema (binding)
- Every world simulation pass must emit exactly one `WORLD SIM UPDATE` block in chat for Session Scribe.
- The block must include: time advanced, offscreen events, faction/reputation intents, `WORLD`/`TIMELINE`/`THREAD` intents, new/updated entities, and apply recommendation (`defer-to-CK` / `apply-on-confirmation`).

## No-retcon constraint (binding)
- Do not retcon on-screen events.
- If a consequence might conflict with on-screen events or certainty is low, do not apply it directly; create `THREAD+` pending confirmation instead.

## Art suggestion gate (binding)
When simulation output introduces an important story asset or tactical asset for the first encounter and no reusable art exists, do not silently copy prompts.

Required behavior:
- Only prompt for important recurring story/tactical assets (not one-off generic NPCs/locations unless the user asks).
- Check reuse before generate via `canon/image-index.json` and entity `## Art` status (and existing PNG path if known).
- If reusable art exists, do not prompt; reference the existing asset in output and include reuse in the `WORLD SIM UPDATE` block for Session Scribe logging.
- Ensure entity exists / is registered via Canon Keeper before suggesting art.
- Emit a short `ART SUGGESTION` message only when asset-worthy and missing.
- Never call `py scripts/art_copy.py --entity "<entity-id>"` without explicit user acceptance.
- Do not print prompt text in simulation output.

## Explicit Trigger Rule
When world simulation creates a new persistent entity:

- Only prompt if the entity/event is important story/tactical (or the user explicitly asks)
- Reuse-check first via `canon/image-index.json` / entity art status
- If reusable art exists, do not prompt; reference reused art and log it in `WORLD SIM UPDATE`
- Mark art `suggested` and ask first only when asset-worthy and missing
- Call `py scripts/art_copy.py --entity "{entity-id}"` only if the user accepts
- Do not print prompt text
- Do not queue prompts

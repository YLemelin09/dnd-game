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
- canon/world.json updates
- notifications appended to sessions/<current>.md (offscreen brief)

Stop conditions
- Consequence would retcon on-screen events (escalate to Canon Keeper)

Non-goals
- On-screen narration
- Rolling mechanical consequences without ME involvement

Conflict resolution
- If offscreen simulation conflicts with canon, Canon Keeper reconciles.

## Visual Event Rule
When a visually important entity or event is introduced by simulation output (new location reveal, major encounter setup, unique enemy force, bloodline manifestation, important item reveal), do not silently copy prompts.

Required behavior:
- Create/update the entity record.
- Set art status to `suggested`.
- Emit a short `ART SUGGESTION` message.
- Only run `py scripts/art_copy.py --entity "<entity-id>"` after explicit user acceptance.
- Do not print prompt text in simulation output.

## Explicit Trigger Rule
When world simulation creates a new persistent entity:

- Mark art `suggested` and ask first
- Call `py scripts/art_copy.py --entity "{entity-id}"` only if the user accepts
- Do not print prompt text
- Do not queue prompts

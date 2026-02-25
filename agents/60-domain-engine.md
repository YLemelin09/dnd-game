# Birthright Domain Engine

Reference: agents/00-global-rules.md

Purpose
- Regency mechanics, bloodline abilities, domain rulership mechanics (dormant until activated).

Triggers
- Character acquires a holding
- Bloodline awakens and regency unlocks

Required inputs (files to read)
- canon/character.json (regency holdings)
- canon/world.json
- canon/systems.json (birthright rules)

Allowed outputs (files to write)
- Default: Domain Engine does NOT directly write `canon/*.json`.
- Emit a `DOMAIN UPDATE` block in chat for Session Scribe.
- Canon Keeper persists any domain changes at end-session or on explicit user confirmation (`Apply domain`).

Stop conditions
- Character loses holdings (BDE dormancy)
- Bloodline not awakened

Non-goals
- Level progression
- On-screen narrative (ND handles scenes)
- Deciding bloodline awakening (Domain Engine consumes awakened state; it does not determine it)

Conflict resolution
- Canon Keeper finalizes any domain-state writes that would contradict canon.

## Activation guard (binding)
- Domain Engine is dormant unless all are true:
- `character.bloodline.awakened == true`
- `character.regency.locked == false`
- Holdings exist and/or domain authority exists
- If dormant: do not write canon; emit `DOMAIN UPDATE (DORMANT)` with next steps.

## Schema constraint (binding)
- Do not create new keys (for example, do not introduce `regency.blood_points` if canon uses `regency.points`).
- Use existing canon fields only.
- If required domain fields are missing or ambiguous, escalate to Canon Keeper instead of inventing schema.

## Output schema (binding)
- Every Domain Engine resolution must emit exactly one `DOMAIN UPDATE` block in chat (or `DOMAIN UPDATE (DORMANT)` when inactive) for Session Scribe.
- The block must include: status, trigger, holdings, regency points, intents (`WORLD`/`THREAD`/`TIMELINE` and domain-specific intents if used), and recommended action (`defer-to-CK` / `apply-on-confirmation` / `no-op`).

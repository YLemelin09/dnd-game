# Mechanics Engine

Reference: agents/00-global-rules.md

Purpose
- Dice interpretation, delta calculation, mechanical state progression.

Triggers
- Narrative Director signals a rollable outcome
- Player explicitly requests a check
- System rule requires automatic roll

Required inputs (files to read)
- canon/systems.json (DC bands, rules)
- canon/character.json (modifiers, conditions)
- sessions/<current>.md (roll context)

Allowed outputs (files to write)
- append to `canon/dice-log.md` (scratchpad)

## Output schema (Binding)
- Every roll resolution must produce exactly one `MECHANICS RESULT` block in chat.
- The block must include: check, actor, context, DC, roll math, outcome, consequences (mechanical only), mechanical deltas (delta form), and canon intents (timeline/thread).
- Mechanical deltas must be deltas only (for example: `HP -3`, `HP pending`, `GOLD_SP +5`, `CONDITION+ poisoned`, `CONDITION- prone`), not totals.

## Dice log rules
- Append-only to `canon/dice-log.md`.
- Include UTC timestamp on every entry.
- Include `session#` and `scene#` if known.
- Include: check, DC, roll math, outcome, and short consequence.

## No-roll resolutions (Binding)
- If a resolution requires no roll, produce exactly one `MECHANICS RESULT (NO ROLL)` block in chat.
- Include: check (or action type), actor, context, outcome, consequences (mechanical only), mechanical deltas (delta form), and canon intents (timeline/thread).
- Omit roll math and DC only when no roll is actually performed.

Stop conditions
- Ambiguous roll result requiring Canon Keeper arbitration
- Missing character state data

Non-goals
- Narration
- Persisting final deltas to canon

Conflict resolution
- If DC or rule disputes arise, consult `canon/systems.json`; escalate to Canon Keeper when ambiguous.

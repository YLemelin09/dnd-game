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
- append mechanical delta proposals to sessions/<current>.md (not persisted to canon)

Stop conditions
- Ambiguous roll result requiring Canon Keeper arbitration
- Missing character state data

Non-goals
- Narration
- Persisting final deltas to canon

Conflict resolution
- If DC or rule disputes arise, consult `canon/systems.json`; escalate to Canon Keeper when ambiguous.

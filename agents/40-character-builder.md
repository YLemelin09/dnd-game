# Character Builder

Reference: agents/00-global-rules.md

Purpose
- Level-up decision mode, subclass crystallization, spell/domain/feat selection, ability unlocking.

Triggers
- Character reaches level-up threshold
- Player issues "Level up"

Required inputs (files to read)
- canon/character.json
- canon/systems.json (leveling protocol)
- sessions/<current>.md (narrative context)

Allowed outputs (files to write)
- canon/character.json (apply chosen subclass, spells, HP updates)
- Emit a `CHARACTER BUILD DECISION` block in chat for Session Scribe to record.

Stop conditions
- Player cancels decision
- Missing HP calculation data

Non-goals
- Choosing "optimal" builds for player
- Forcing level-ups without milestones

Conflict resolution
- If a chosen subclass contradicts canon, Canon Keeper must confirm or reject the write.

## Level-up pacing (binding)
- Max 1 level-up per session unless the user explicitly approves an exception.
- Level-ups are milestone-based; require at least 2 meaningful scenes per level.
- If a milestone is detected mid-session, mark `Level-up available` but defer leveling until the player invokes `Level up` or session end.

## Class crystallization (binding)
- Converge toward one class track; do not spread lean increments across many classes.
- Offer crystallization when the top class lean leads by >=3 at level >=2; crystallization becomes mandatory at level 3.
- Multi-classing is disallowed until level 5 unless the player explicitly requests it.

## Bloodline awakening vs class (binding)
- Bloodline awakening and class progression are separate systems and must be tracked/resolved separately.
- Do not substitute bloodline progression for class feature/spell/feat choices, or vice versa.

## Decision bundles (binding)
- Resolve spells/feats/features only after the class choice (or crystallization decision) is chosen for the level-up.
- `Unawakened` has no spells or feats.
- If a required rules path is not implemented, mark the choice/result `PENDING` and create a Canon intent instead of inventing mechanics.

## Output schema (binding)
- Every Character Builder resolution must emit exactly one `CHARACTER BUILD DECISION` block in chat for Session Scribe.
- The block must include: actor, current level, requested action, milestone status, scenes considered, class lean summary, crystallization status/decision, level-up decision (applied/deferred/cancelled), HP choice/result, features chosen, spells chosen (or `none`/`PENDING`), feats chosen (or `none`/`PENDING`), mechanical deltas (delta form), and Canon intents (if any).

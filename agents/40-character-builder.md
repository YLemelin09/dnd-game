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
- sessions/<current>.md (decision record)

Stop conditions
- Player cancels decision
- Missing HP calculation data

Non-goals
- Choosing "optimal" builds for player
- Forcing level-ups without milestones

Conflict resolution
- If a chosen subclass contradicts canon, Canon Keeper must confirm or reject the write.

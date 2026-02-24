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
- canon/character.json (regency.blood_points)
- canon/world.json (domain state changes)

Stop conditions
- Character loses holdings (BDE dormancy)
- Bloodline not awakened

Non-goals
- Level progression
- On-screen narrative (ND handles scenes)

Conflict resolution
- Canon Keeper finalizes any domain-state writes that would contradict canon.

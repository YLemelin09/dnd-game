# AGENTS - Entrypoint and Reading Guide

This file is the short, human-facing entrypoint to the campaign engine rules. It provides a routing table, core invariants, and required-reading instructions. Detailed specifications live under `/agents`, `/rules`, and `/commands`.

Required reading (always):
- agents/00-global-rules.md
- rules/birthright.md
- rules/progression.md
- rules/dice.md
- rules/logging.md
- commands/commands.md
- commands/validate.md
- commands/begin-end-session.md

Before narrating, rolling, or writing to `canon/*.json`, the acting agent MUST read the relevant files above and the agent file(s) for the role being executed.

How to choose an agent (routing table)
- Player input is a narrative action -> Narrative Director (`agents/10-narrative-director.md`)
- Player requests a check or ND signals a roll -> Mechanics Engine (`agents/20-mechanics-engine.md`)
- Mechanics Engine produces deltas or a canonical write is required -> Canon Keeper (`agents/30-canon-keeper.md`)
- A level-up decision is required -> Character Builder (`agents/40-character-builder.md`)
- Time passes or offscreen consequences needed -> World Simulation Engine (`agents/50-world-simulation.md`)
- Dominion/regency actions (when active) -> Birthright Domain Engine (`agents/60-domain-engine.md`)

Core invariants
- Canonical truth lives in `canon/*.json` (`character.json`, `world.json`, `systems.json`, `time.json`).
- Session logs are append-only; do not retroactively edit past session text.
- Session logging may be deferred until checkpoint or `end session`; do not require per-turn recap writes during active play.
- Mechanical deltas are recorded in the session record and persisted only by Canon Keeper at `end session`.
- Max one level per session; class crystallization and bloodline awakening are separate tracks.

Note: Markdown files do not import automatically. This entrypoint lists required docs; every agent/process must explicitly open and read the referenced markdown before acting.

Files created by this refactor are in `/agents`, `/rules`, and `/commands`. See those folders for the authoritative, detailed specs.

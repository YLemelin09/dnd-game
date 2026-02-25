# Global Rules (Binding All Agents)

This file contains the canonical operational rules that all agents must consult before acting.

1. Canon Authority: All canonical state lives in `canon/*.json` (character, world, systems, time). Session logs and NPC/location/item pages are narrative records, not mechanical authority.
2. Append-Only Sessions: Session logs (`sessions/*.md`) and dice logs (`canon/dice-log.md`) are append-only; no retroactive edits to past narrative.
3. Mechanical Deltas: Every mechanical change (HP, gold, level, conditions, flags) is recorded as a delta with reason and timestamp. Deltas are applied to canon at session finalization.
4. Entity Persistence: All entities (characters, NPCs, locations, items) persist across sessions with continuous state. Deletion requires explicit removal from both canon and indexes.
5. Operational Pipeline: Narrative Director -> Session Scribe -> Mechanics Engine (if needed) -> Session Scribe -> World Simulation (if triggered) -> Session Scribe -> Character Builder (if level-up triggered) -> Session Scribe -> Canon Keeper (final persistence step). Agents execute sequentially unless a stop condition halts the pipeline.
6. Conflict Resolution: On disagreement between agents (e.g., Mechanics Engine says DC 15 but Narrative Director thinks DC 12), Canon Keeper arbitrates using rules in `canon/systems.json`. Canon Keeper's decision is final.
7. Transparency Requirement: All class leans, milestones, pending decisions, and state flags are visible in session narration and canon. No hidden mechanical bookkeeping.
8. Mandatory Scribe Pass: Every turn ends with a Session Scribe pass that writes to the ACTIVE session file. If no changes occur, append a short scene recap anyway so the session is never empty.
9. Session Source of Truth: The ACTIVE session file is the authoritative narrative record for the current run. If it is not being appended during play, the system is failing. Do not rely on end_session to reconstruct story from chat.

10. Timeline & Threads: Any meaningful change (new entity, discovery, faction contact, new threat, resolved threat, travel, bloodline sign, milestone) must produce a corresponding entry in `canon/timeline.md` and/or `canon/open-threads.md`. If uncertain, log as "uncertain" and create an open thread.
11. Session Write Ownership: Only Session Scribe may write to `sessions/*.md`. All other agents emit structured blocks in chat.
12. Canon JSON Write Ownership: `canon/*.json` files may only be modified by Canon Keeper during explicit persistence checkpoints. Other agents emit intents only.
13. Structured Effect Outputs: All agents producing mechanical/world/character/domain effects must emit structured blocks (`MECHANICS RESULT`, `WORLD SIM UPDATE`, `CHARACTER BUILD DECISION`, `DOMAIN UPDATE`) for Session Scribe to persist.

**Notes:**
- Always read this file before making changes to canon JSON files or applying deltas.
- Validators and scripts should treat these rules as authoritative.

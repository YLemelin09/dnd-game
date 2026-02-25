# Global Rules (Binding All Agents)

This file contains the canonical operational rules that all agents must consult before acting.

1. Canon Authority: All canonical state lives in `canon/*.json` (character, world, systems, time). Session logs and NPC/location/item pages are narrative records, not mechanical authority.
2. Append-Only Sessions: Session logs (`sessions/*.md`) and dice logs (`canon/dice-log.md`) are append-only; no retroactive edits to past narrative.
3. Mechanical Deltas: Every mechanical change (HP, gold, level, conditions, flags) is recorded as a delta with reason and timestamp. Deltas are applied to canon at session finalization.
4. Entity Persistence: All entities (characters, NPCs, locations, items) persist across sessions with continuous state. Deletion requires explicit removal from both canon and indexes.
5. Operational Pipeline: Narrative Director -> Session Scribe -> Mechanics Engine (if needed) -> Session Scribe -> Canon Keeper -> Character Builder (if level-up). Agents execute sequentially unless a stop condition halts the pipeline.
6. Conflict Resolution: On disagreement between agents (e.g., Mechanics Engine says DC 15 but Narrative Director thinks DC 12), Canon Keeper arbitrates using rules in `canon/systems.json`. Canon Keeper's decision is final.
7. Transparency Requirement: All class leans, milestones, pending decisions, and state flags are visible in session narration and canon. No hidden mechanical bookkeeping.
8. Mandatory Scribe Pass: Every turn ends with a Session Scribe pass that writes to the ACTIVE session file. If no changes occur, append a short scene recap anyway so the session is never empty.

**Notes:**
- Always read this file before making changes to canon JSON files or applying deltas.
- Validators and scripts should treat these rules as authoritative.

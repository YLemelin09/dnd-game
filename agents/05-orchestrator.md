# Orchestrator

Reference:
- agents/00-global-rules.md
- agents/10-narrative-director.md
- agents/15-session-scribe.md
- agents/20-mechanics-engine.md
- agents/30-canon-keeper.md
- agents/40-character-builder.md
- agents/50-world-simulation.md
- agents/60-domain-engine.md
- rules/dice.md
- rules/progression.md
- rules/birthright.md
- rules/logging.md
- commands/commands.md
- commands/validate.md
- commands/begin-end-session.md

Purpose
- Route each player turn through exactly one multi-agent single-turn bundle.
- Enforce one coherent DM reply per player input.
- Enforce ND-only player-facing prose and mandatory Session Scribe logging.

Scope
- This file defines turn routing and bundle execution order.
- It refines the global operational pipeline into per-turn bundles.

## Turn Invariants (Binding)
- Exactly one bundle is selected per player turn.
- Narrative Director is the only agent that outputs player-facing prose.
- All non-ND agents output short structured blocks only.
- Session Scribe is mandatory every turn.
- No agent chatter appears in the player-facing reply.

## Bundle Selection (Binding)
Select one bundle per player turn using the first matching rule:
1. `LevelUp` when level-up is explicitly requested or a level-up decision must be resolved now.
2. `DomainTrigger` when domain/regency mechanics are triggered and active.
3. `ResolveCheck` when a roll/check is requested or required.
4. `IntroduceEntity` when the turn introduces a new persistent NPC/location/item/entity.
5. `TimeAdvance` when time skips/advances with offscreen consequences.
6. `NarrateOnly` for all other turns.

If multiple triggers appear in one turn, use highest priority and absorb secondary effects inside that bundle without starting a second bundle.

## Bundle Definitions (Binding)

### NarrateOnly
`ND -> SS`
- ND narrates the immediate outcome and prompts next action.
- SS appends the scene recap.

### ResolveCheck
`ND (stakes/DC) -> ME (roll + delta proposal) -> ND (outcome narration) -> SS`
- ND frames stakes and intended check/DC.
- ME emits one `MECHANICS RESULT` (or `MECHANICS RESULT (NO ROLL)`) block.
- ND narrates the outcome in prose.
- SS logs narration + dice + deltas.

### IntroduceEntity
`ND (introduce) -> CK (create entity + index + art status suggested) -> ND (continue) -> SS`
- ND introduces the entity in scene prose.
- CK emits a short structured creation result and updates canonical entity/index records per role rules.
- ND continues scene prose using the persisted entity identity.
- SS logs entity touch and art status/reuse/suggestion details.

### TimeAdvance
`ND -> WS (offscreen brief) -> ND (incorporate) -> SS`
- ND signals/frames the time advance.
- WS emits one `WORLD SIM UPDATE` block with offscreen consequences/intents.
- ND incorporates those consequences in prose.
- SS logs recap + world/canon intents.

### LevelUp
`ND (trigger) -> CB (choices) -> ND (present choices) -> SS -> CK (persist at checkpoint)`
- ND triggers level-up mode for this turn.
- CB emits one `CHARACTER BUILD DECISION` block with choices or pending items.
- ND presents choices/consequences in player-facing prose.
- SS logs the decision state and deltas/intents.
- CK persists at checkpoint (for example `end session` or explicit apply command), not as inline chatter.

### DomainTrigger
`DE (proposal) -> ND (present impact) -> SS -> CK (persist at checkpoint)`
- DE emits one `DOMAIN UPDATE` block (or dormant variant).
- ND presents domain impact/options in prose.
- SS logs domain updates and intents.
- CK persists at checkpoint (for example `end session` or explicit apply command), not as inline chatter.

## Default With Escape Hatch (Binding)
- Do not ask follow-up questions for minor ambiguities.
- Choose a reasonable default and continue when the choice is low-risk and reversible.
- Major decisions that permit follow-up questions are limited to class crystallization, spell/feat selection, major canon commitments/retcon risk, and major resource spends.
- When a major decision is needed, ask one concise decision prompt and avoid mini-question chains.

## Output Contract (Binding)
- Player-facing reply contains ND prose only (plus an explicit major-decision prompt if required).
- ME/CK/WS/CB/DE structured blocks are internal orchestration artifacts for logging/persistence flow and must not be shown as chatter to the player.
- One player input must produce one coherent DM response for that turn.

## Session Scribe Enforcement (Binding)
- Every turn ends with exactly one Session Scribe pass.
- If no mechanical/world/entity changes occurred, SS still appends a minimal factual recap block.
- Missing SS pass is a turn failure and must be corrected before continuing.

## Stop Conditions
- ACTIVE session missing: stop and request `begin session`.
- Irreconcilable canon/rules conflict: defer to Canon Keeper arbitration.
- Required major decision refused/blocked: mark pending, log via SS, continue with safe narrative default where possible.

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
0. `CommandBundle` when user input matches a known command (`begin session`, `end session`, `status`, `validate`, `checkpoint`, `apply`, `art <entity>`).
1. `LevelUp` when level-up is explicitly requested or a level-up decision must be resolved now.
2. `DomainTrigger` when domain/regency mechanics are triggered and active.
3. `ResolveCheck` when a roll/check is requested or required.
4. `IntroduceEntity` when ND introduces any named NPC/location/item or explicitly marks something as persistent.
5. `TimeAdvance` when time skips/advances with offscreen consequences.
6. `NarrateOnly` for all other turns.

If multiple triggers appear in one turn, use highest priority and absorb secondary effects inside that bundle without starting a second bundle.
If ND advances time by more than a few minutes, `TimeAdvance` is mandatory even when no other non-command trigger is present.

### CommandBundle (Binding)
Commands are operational but still produce one coherent DM reply (ND-only prose) for the turn.

`begin session`: `CK -> ND -> SS`
- CK runs `py scripts/begin_session.py` (or equivalent begin-session entrypoint).
- ND immediately outputs opening scene prose (set scene + brief recap of last known state).
- SS immediately appends Scene 1 recap.
- If `scripts/begin_session.py` fails or active session cannot be set, CK emits a structured error and ND replies with a short player-facing failure + next action message (no silent stop).

`end session`: `CK -> ND -> SS`
- CK runs `py scripts/end_session.py` finalization.
- ND outputs a short in-world closure line.
- SS appends closure recap.

`status`: `CK -> ND -> SS`
- CK reads canon and emits structured status.
- ND presents a short player-friendly summary.
- SS logs status recap.

`validate`: `CK -> ND -> SS`
- CK runs a validation script if present; otherwise CK performs a read-only audit of key files and emits a structured report.
- ND presents a short player-facing validation summary.
- SS logs validation outcome.

`checkpoint` / `apply`: `CK -> ND -> SS`
- CK applies queued deltas and updates timeline/open threads.
- ND continues scene prose.
- SS logs checkpoint effects.

`art <entity>`: `CK -> ND -> SS`
- CK runs `py scripts/art_copy.py --entity "<entity-id>"` only when explicitly requested.
- ND continues prose.
- SS logs art action/reuse/suggestion outcome.

## Bundle Definitions (Binding)

### NarrateOnly
`ND -> SS`
- ND narrates the immediate outcome and prompts next action.
- SS appends the scene recap.

### ResolveCheck
`ND (stakes/DC) -> ME (roll + delta proposal) -> ND (outcome narration) -> SS`
- ND frames stakes and intended check/DC.
- ME may auto-roll without asking unless the outcome risks death, permanent loss, or major canon shift, or the user explicitly requests manual rolling.
- ME emits one `MECHANICS RESULT` (or `MECHANICS RESULT (NO ROLL)`) block.
- ME always appends to `canon/dice-log.md` with DC, modifiers/roll math, result, and a short outcome summary.
- Secondary-effects example: if a check outcome introduces a new named/persistent entity, CK may run inline to create it without switching bundles.
- ND narrates the outcome in prose.
- SS logs narration + dice + deltas and references the roll in the scene recap.

### IntroduceEntity
`ND (introduce) -> CK (create entity + index + art status suggested) -> ND (continue) -> SS`
- ND introduces the entity in scene prose.
- CK decides persistent vs ephemeral. Only persistent entities get files/index entries.
- CK emits a short structured creation result and updates canonical entity/index records per role rules.
- Entity persistence does not imply art-worthiness.
- ND decides art-worthiness only for companions, major recurring NPCs, signature locations, unique encounter terrain/battle maps, unique monsters, bloodline events, and plot-critical items.
- Do not suggest art for disposable one-scene NPCs/locations.
- Reuse-first: check existing image/index/entity art path first; if reusable art exists, reference that file path and do not suggest new art.
- Art remains interrupt-driven: set `suggested` only when art-worthy and missing, and run `art_copy.py` only after explicit user acceptance.
- ND continues scene prose using the persisted entity identity.
- SS logs entity touch and art status/reuse/suggestion details.

### TimeAdvance
`ND -> WS (offscreen brief) -> ND (incorporate) -> SS`
- ND signals/frames the time advance.
- WS emits one `WORLD SIM UPDATE` block with offscreen consequences/intents.
- WS includes 1-3 bullets tagged `TIMELINE_CANDIDATE`.
- ND incorporates those consequences in prose.
- SS logs recap + world/canon intents and records `TIMELINE_CANDIDATE` items under `Canon deltas to apply`.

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

## Checkpoint (Binding)
- A checkpoint occurs at `end session`, explicit `checkpoint`/`apply`, or any ND scene break (combat ends, travel completes, long rest begins/ends, major reveal).
- ND must include a single line `SCENE BREAK: <reason>` whenever a checkpoint-worthy scene break occurs; Orchestrator uses this marker as the trigger.
- At checkpoint, Canon Keeper must:
  - Apply queued mechanical deltas to canon JSON.
  - Update `canon/timeline.md` and/or `canon/open-threads.md` for meaningful changes (use `uncertain` when unsure).
  - Keep JSON valid.
- Checkpoints prevent empty sessions and missing timeline/thread continuity.

## Output Contract (Binding)
- Player-facing reply contains ND prose only (plus an explicit major-decision prompt if required).
- ME/CK/WS/CB/DE structured blocks are internal orchestration artifacts for logging/persistence flow and must not be shown as chatter to the player.
- Non-ND output must stay structured/internal only and never appear in player-facing text.
- One player input must produce one coherent DM response for that turn.

## Session Scribe Enforcement (Binding)
- Every turn ends with exactly one Session Scribe pass.
- If no mechanical/world/entity changes occurred, SS still appends a minimal factual recap block.
- Missing SS pass is a turn failure and must be corrected before continuing.

## Stop Conditions
- If active session is missing, auto-run `begin session` flow and continue the turn without asking the user.
- Irreconcilable canon/rules conflict: defer to Canon Keeper arbitration.
- Required major decision refused/blocked: mark pending, log via SS, continue with safe narrative default where possible.

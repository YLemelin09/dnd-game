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
- Enforce ND-only player-facing prose and deferred Session Scribe logging at checkpoints and `end session`.

Scope
- This file defines turn routing and bundle execution order.
- It refines the global operational pipeline into per-turn bundles.

## Turn Invariants (Binding)
- Exactly one bundle is selected per player turn.
- Narrative Director is the only agent that outputs player-facing prose.
- All non-ND agents output short structured blocks only.
- Session Scribe is mandatory at checkpoint and `end session`, optional between flushes.
- No agent chatter appears in the player-facing reply.

## Bundle Selection (Binding)
Select one bundle per player turn using the first matching rule:
0. `CommandBundle` when user input matches a known command (`begin session`, `end session`, `status`, `validate`, `checkpoint`, `apply`, `art <entity>`).
1. `LevelUp` when level-up is explicitly requested or a level-up decision must be resolved now.
2. `DomainTrigger` when domain/regency mechanics are triggered and active.
3. `ResolveCheck` when a roll/check is requested or required.
4. `IntroduceEntity` when ND introduces any named NPC/location/item or explicitly marks something as persistent.
5. `TimeAdvance` when time skips or advances with offscreen consequences.
6. `NarrateOnly` for all other turns.

If multiple triggers appear in one turn, use the highest priority and absorb secondary effects inside that bundle without starting a second bundle.
If ND advances time by more than a few minutes, `TimeAdvance` is mandatory even when no other non-command trigger is present.

### CommandBundle (Binding)
Commands are operational but still produce one coherent DM reply (ND-only prose) for the turn.

`begin session`: `CK -> ND`
- CK runs `py scripts/begin_session.py` (or equivalent begin-session entrypoint).
- ND immediately outputs opening scene prose (set scene plus brief recap of last known state).
- No recap write is required until a later checkpoint or `end session`.
- If `scripts/begin_session.py` fails or active session cannot be set, CK emits a structured error and ND replies with a short player-facing failure plus next-action message.

`end session`: `ND -> SS -> CK -> ND`
- ND outputs a short closure or setup line for the recap pass.
- SS appends the deferred recap blocks needed to summarize play since the last flush.
- CK runs `py scripts/end_session.py` finalization.
- ND outputs a short in-world closure line.

`status`: `CK -> ND`
- CK reads canon and emits structured status.
- ND presents a short player-friendly summary.
- SS logs status only if the player explicitly wants a checkpointed record.

`validate`: `CK -> ND`
- CK runs a validation script if present; otherwise CK performs a read-only audit of key files and emits a structured report.
- ND presents a short player-facing validation summary.
- SS logs validation only if the player explicitly wants a checkpointed record.

`checkpoint` / `apply`: `CK -> ND -> SS`
- CK applies queued deltas and updates timeline/open threads.
- ND continues scene prose.
- SS flushes the checkpoint recap.

`art <entity>`: `CK -> ND`
- CK runs `py scripts/art_copy.py --entity "<entity-id>"` only when explicitly requested.
- ND continues prose.
- SS logs art action, reuse, or suggestion outcome at the next checkpoint or immediately if needed for auditability.

## Bundle Definitions (Binding)

### NarrateOnly
`ND`
- ND narrates the immediate outcome and prompts next action.
- No session write is required until a checkpoint or `end session`.

### ResolveCheck
`ND (stakes/DC) -> ME (roll + delta proposal) -> ND (outcome narration)`
- ND frames stakes and intended check/DC.
- ME may auto-roll without asking unless the outcome risks death, permanent loss, or major canon shift, or the user explicitly requests manual rolling.
- ME emits one `MECHANICS RESULT` (or `MECHANICS RESULT (NO ROLL)`) block.
- ME always appends to `canon/dice-log.md` with DC, modifiers or roll math, result, and a short outcome summary.
- Secondary-effects example: if a check outcome introduces a new named or persistent entity, CK may run inline to create it without switching bundles.
- ND narrates the outcome in prose.
- Session Scribe flushes narration, dice, and deltas at the next checkpoint or `end session`.

### IntroduceEntity
`ND (introduce) -> CK (create entity + index + art status suggested) -> ND (continue)`
- ND introduces the entity in scene prose.
- CK decides persistent vs ephemeral. Only persistent entities get files or index entries.
- CK emits a short structured creation result and updates canonical entity and index records per role rules.
- Entity persistence does not imply art-worthiness.
- ND decides art-worthiness only for companions, major recurring NPCs, signature locations, unique encounter terrain or battle maps, unique monsters, bloodline events, and plot-critical items.
- Do not suggest art for disposable one-scene NPCs or locations.
- Reuse-first: check existing image, index, or entity art path first; if reusable art exists, reference that file path and do not suggest new art.
- Art remains interrupt-driven: set `suggested` only when art-worthy and missing, and run `art_copy.py` only after explicit user acceptance.
- ND continues scene prose using the persisted entity identity.
- Session Scribe logs entity touch and art status at the next checkpoint or `end session`.

### TimeAdvance
`ND -> WS (offscreen brief) -> ND (incorporate)`
- ND signals or frames the time advance.
- WS emits one `WORLD SIM UPDATE` block with offscreen consequences and intents.
- WS includes 1-3 bullets tagged `TIMELINE_CANDIDATE`.
- ND incorporates those consequences in prose.
- Session Scribe logs recap plus world and canon intents at the next checkpoint or `end session`.

### LevelUp
`ND (trigger) -> CB (choices) -> ND (present choices) -> CK (persist at checkpoint)`
- ND triggers level-up mode for this turn.
- CB emits one `CHARACTER BUILD DECISION` block with choices or pending items.
- ND presents choices and consequences in player-facing prose.
- Session Scribe logs the decision state and deltas at the next checkpoint or `end session`.
- CK persists at checkpoint (for example `end session` or explicit `apply`), not as inline chatter.

### DomainTrigger
`DE (proposal) -> ND (present impact) -> CK (persist at checkpoint)`
- DE emits one `DOMAIN UPDATE` block (or dormant variant).
- ND presents domain impact or options in prose.
- Session Scribe logs domain updates and intents at the next checkpoint or `end session`.
- CK persists at checkpoint (for example `end session` or explicit `apply`), not as inline chatter.

## Default With Escape Hatch (Binding)
- Do not ask follow-up questions for minor ambiguities.
- Choose a reasonable default and continue when the choice is low-risk and reversible.
- Major decisions that permit follow-up questions are limited to class crystallization, spell or feat selection, major canon commitments or retcon risk, and major resource spends.
- When a major decision is needed, ask one concise decision prompt and avoid mini-question chains.

## Checkpoint (Binding)
- A checkpoint occurs at `end session`, explicit `checkpoint` or `apply`, or any ND scene break (combat ends, travel completes, long rest begins or ends, major reveal).
- ND must include a single line `SCENE BREAK: <reason>` whenever a checkpoint-worthy scene break occurs; Orchestrator uses this marker as the trigger.
- At checkpoint, Canon Keeper must:
  - Apply queued mechanical deltas to canon JSON.
  - Update `canon/timeline.md` and or `canon/open-threads.md` for meaningful changes (use `uncertain` when unsure).
  - Keep JSON valid.
- Checkpoints prevent empty sessions and missing timeline or thread continuity.

## Output Contract (Binding)
- Player-facing reply contains ND prose only (plus an explicit major-decision prompt if required).
- ME, CK, WS, CB, and DE structured blocks are internal orchestration artifacts for logging and persistence flow and must not be shown as chatter to the player.
- Non-ND output must stay structured and internal only and never appear in player-facing text.
- One player input must produce one coherent DM response for that turn.

## Session Scribe Enforcement (Binding)
- Session Scribe must flush before `end session` finalization and at any explicit checkpoint.
- If no mechanical, world, or entity changes occurred between flushes, SS may append one compact recap block covering the quiet stretch.
- Missing the final flush before `end session` is a session failure and must be corrected before finalization.

## Stop Conditions
- If active session is missing, auto-run `begin session` flow and continue the turn without asking the user.
- Irreconcilable canon or rules conflict: defer to Canon Keeper arbitration.
- Required major decision refused or blocked: mark pending, flush via SS at the next checkpoint, and continue with a safe narrative default where possible.

# AI Context Prompt: Persistent DM Campaign Engine (Repo Audit Snapshot)

Use this as boot context for a new LLM instance operating this campaign repository.  
Priority rule: treat `canon/*.json` as mechanical source of truth, and use sessions/timeline/open-threads as narrative history.  
When canon and logs conflict, preserve both and label as `UNCERTAIN` until Canon Keeper reconciliation.

## SECTION 1 — SYSTEM PURPOSE (architecture)

- This repo implements a persistent, AI-driven tabletop RPG DM engine for a dark-fantasy Birthright-inspired campaign centered on Vaelor.
- The design goal is continuity across sessions: narrative, entities, and mechanical state persist between runs via canonical files.
- It uses a multi-agent architecture with explicit role boundaries (narration, mechanics, canon persistence, world simulation, level-up, domain play).
- It enforces one coherent DM response per player turn via a bundle router (`agents/05-orchestrator.md`).
- ND-only prose is a hard contract: only Narrative Director may output player-facing narrative text.
- Session logging is mandatory each turn through Session Scribe, append-only, with scene-based recap structure.
- Mechanical changes are intended to be recorded as deltas in session logs first, then persisted by Canon Keeper at checkpoints.
- Campaign supports dual progression tracks: character level/class crystallization and separate bloodline/regency systems.
- Art generation is integrated but interrupt-driven: suggest when significant, copy prompt only on explicit user acceptance, and reuse existing assets first.
- Operational commands (`begin session`, `end session`, `validate`, `art`, etc.) are documented as command bundles/scripts, not ad hoc chat behaviors.

## SECTION 2 — REPOSITORY STRUCTURE

- `agents/`: role specs and orchestration contracts.
  - Includes global rules, orchestrator, and per-agent files (ND, SS, ME, CK, CB, WS, DE).
- `canon/`: authoritative persistent state + continuity docs.
  - JSON: `character.json`, `world.json`, `systems.json`, `time.json`.
  - Markdown logs/state: `timeline.md`, `open-threads.md`, `dice-log.md`, `validator.md`.
  - Also includes `image-index.json` for art metadata.
- `commands/`: command behavior docs.
  - `commands.md`, `validate.md`, `begin-end-session.md`.
- `rules/`: mechanical and operational rule docs.
  - `dice.md`, `progression.md`, `birthright.md`, `logging.md`, `images.md`.
- `scripts/`: automation entrypoints.
  - `begin_session.py`, `end_session.py`, `art_copy.py`, `art_sync.py`, `backfill_art.py`, legacy `render_images.py`.
- `npcs/`, `locations/`, `items/`: entity registries and per-entity markdown files (with optional colocated PNG assets).
  - Each has index JSON (`npc-index.json`, `location-index.json`, `item-index.json`).
- `sessions/`: campaign premise + chronological session logs (`000`..`003`).
- `images/`: duplicate/legacy image index plus prompt scratch file.
- `snapshots/`: end-session snapshots of combined canon state.
- `useful-prompts/`: meta prompt files for repository audits.
- `AGENTS.md`: routing/required-reading entrypoint.
- `docs/`: not present in this repository.

## SECTION 3 — CORE ARCHITECTURE

### Multi-agent model

- Orchestrator (`agents/05-orchestrator.md`) selects exactly one turn bundle by priority and routes agent execution.
- ND-only prose rule: Narrative Director is the only player-facing voice.
- Non-ND agents output structured/internal blocks only (MECHANICS RESULT, WORLD SIM UPDATE, etc.).
- Session Scribe pass is mandatory every turn, even if nothing changes.

### Agent responsibilities

- `00-global-rules`:
  - Canon authority (`canon/*.json`), append-only sessions/dice log, delta-based persistence, CK arbitration.
  - Adds mandatory timeline/open-thread continuity and write-ownership boundaries.
- `05-orchestrator`:
  - Turn bundle router with strict priority and one-bundle-per-turn constraint.
  - Enforces checkpoint semantics and output contract.
- `10-narrative-director`:
  - Scene narration, stakes framing, player prompts, art-worthiness detection.
  - No direct file writes; triggers Session Scribe.
- `15-session-scribe`:
  - Appends structured scene recaps to active session file.
  - Captures entities, dice, mechanical deltas, canon intents in strict fields.
- `20-mechanics-engine`:
  - Resolves checks/no-check outcomes, computes mechanical deltas.
  - Appends roll scratch entries to `canon/dice-log.md`.
- `30-canon-keeper`:
  - Canon JSON persistence, index/entity consistency, lore arbitration, end-session finalization.
  - Owns canonical writes and art metadata integration.
- `40-character-builder`:
  - Level-up/class crystallization decision mode and choice packaging.
- `50-world-simulation`:
  - Offscreen consequence proposals for time passage/factions/reputation.
- `60-domain-engine`:
  - Birthright regency/domain updates; dormant unless awakening/holdings unlock domain play.

## SECTION 4 — TURN EXECUTION MODEL

### Bundle routing priority (first match wins)

1. `CommandBundle` for known commands (`begin session`, `end session`, `status`, `validate`, `checkpoint`, `apply`, `art <entity>`).
2. `LevelUp` when level-up decision is required/explicit.
3. `DomainTrigger` when domain/regency mechanics activate.
4. `ResolveCheck` when a roll/check is requested or required.
5. `IntroduceEntity` when introducing named persistent NPC/location/item.
6. `TimeAdvance` when time skips with offscreen effects.
7. `NarrateOnly` default.

### Single-bundle absorption rule

- If multiple triggers occur, higher-priority bundle absorbs secondary effects.
- Example from spec: check outcome introduces entity -> CK may create entity inline without switching bundle.

### Bundle execution definitions (contracted)

- `NarrateOnly`: `ND -> SS`.
- `ResolveCheck`: `ND(stakes/DC) -> ME(roll/delta) -> ND(outcome prose) -> SS`.
- `IntroduceEntity`: `ND(introduce) -> CK(persist/index/art status) -> ND(continue) -> SS`.
- `TimeAdvance`: `ND -> WS -> ND -> SS`.
- `LevelUp`: `ND -> CB -> ND -> SS -> CK at checkpoint`.
- `DomainTrigger`: `DE -> ND -> SS -> CK at checkpoint`.
- `CommandBundle` paths:
  - `begin session`: `CK -> ND -> SS` (run `scripts/begin_session.py`, then opening scene prose).
  - `end session`: `CK -> ND -> SS` (run `scripts/end_session.py`).
  - `status`: CK read -> ND summary -> SS log.
  - `validate`: run validator flow/doc audit -> ND summary -> SS log.
  - `checkpoint`/`apply`: CK persists queued deltas -> ND continue -> SS.
  - `art <entity>`: explicit `scripts/art_copy.py --entity "<id>"` -> ND continue -> SS.

### Command/script wiring currently implemented

- Implemented scripts: `begin_session.py`, `end_session.py`, `art_copy.py`, `art_sync.py`, `backfill_art.py`.
- `validate` is documented but no standalone `validate.py`.
- `status`, `checkpoint`, `apply`, `level up` are workflow/agent-driven, not standalone scripts.

## SECTION 5 — CANON & PERSISTENCE MODEL

### Canonical files and roles

- `canon/character.json`: PC mechanical/persona state (stats, inventory, flags, progression, bloodline/regency).
- `canon/world.json`: campaign-level world/faction context, rumors, art pipeline recency.
- `canon/systems.json`: rule conventions (dice, progression, birthright/domain settings, class system policy).
- `canon/time.json`: session lifecycle and runtime markers (`active_session_number`, `last_finalized_session_number`, `session_status`).
- `canon/timeline.md`: chronological notable events and art milestones.
- `canon/open-threads.md`: unresolved hooks/questions and image-generation tasks.
- `canon/dice-log.md`: session scratchpad for roll entries; cleared on end-session in script.
- `canon/image-index.json` (+ duplicate `images/image-index.json`): authoritative-ish image metadata list.

### Delta and logging rules

- Intended process: deltas are recorded in session scene blocks (not directly to canon mid-turn).
- Session Scribe captures:
  - `Mechanical deltas` in delta form (e.g., `HP -3`, not totals).
  - `Canon deltas to apply` with prefixes (`TIMELINE`, `THREAD+`, `THREAD~`, `THREAD-`, etc.).
- Canon Keeper applies confirmed deltas at checkpoint (`end session`, explicit `checkpoint/apply`, scene-break trigger).

### Checkpoint rules

- Checkpoint triggers include:
  - explicit `end session`;
  - explicit `checkpoint/apply`;
  - ND scene breaks (`SCENE BREAK: <reason>`).
- At checkpoint CK should:
  - apply queued deltas to canon JSON,
  - update timeline and open threads,
  - keep JSON valid.

### Known schema conventions in current canon JSON

- `character.json`:
  - scalar stats (`level`, `hp`, `ac`, `gold_sp`, `location`),
  - arrays (`inventory`, `conditions`, `companions`, spell lists),
  - nested systems: `bloodline`, `regency`, `progression`, `combat_state`, `reputation`, `flags`.
- `progression.next_level_requirements` currently uses object with numeric `required` and `progress`.
- `regency` currently uses `points` key (not `blood_points`), matching domain-engine schema warning.
- `time.json` maintains both legacy `session_number` and newer lifecycle fields.
- Index JSON schemas:
  - `npcs`, `locations`, `items` arrays with `id`, `name`, `discovered`, optional `art`.
  - `art` block: `image_id`, `path`, `status`.
- Image index entries:
  - `id`, `entity`, `path`, `status`, `kind`, `updated_at` (+ optional `session`).

## SECTION 6 — ART GENERATION SYSTEM

### Significance gate (importance-on-first-encounter)

- Prompt suggestions should only trigger for asset-worthy entities/events:
  - recurring/plot-relevant NPCs,
  - important hub/dungeon/repeat locations,
  - key/unique items,
  - bloodline manifestations,
  - tactical encounter assets (map first, monster render if unique/special).
- One-off generic NPC/location should not prompt unless user requests.

### Reuse-first behavior

- Before suggesting, system checks:
  - entity `## Art` status,
  - file path existence,
  - `canon/image-index.json`.
- If reusable asset exists, no prompt; narration references existing art and Session Scribe logs reuse path.

### `art_copy.py` + `art_sync.py` workflow

- `art_copy.py` (explicit trigger only):
  - resolves entity and output path/type,
  - generates prompt internally (not printed),
  - copies payload to clipboard,
  - on success persists metadata to entity markdown, local index, both image indexes, world recent copies, timeline/open-threads.
  - sets status `copied` unless PNG already exists (`rendered`).
- `art_sync.py`:
  - scans entity markdown `## Art` sections,
  - flips `Status` to `rendered` when referenced PNG exists and current status is suggested/copied/pending-like.

### Entity folder conventions (md + png)

- NPC: `npcs/<id>/<id>.md` and portrait `npcs/<id>/<id>-portrait.png`.
- Location: `locations/<id>/<id>.md` and view `locations/<id>/<id>-view.png`.
- Item: `items/<id>/<id>.md` and image `items/<id>/<id>.png`.
- Tactical conventions in rules also define encounter/monster roots (`encounters/...`, `monsters/...`), with fallback under locations.

## SECTION 7 — CAMPAIGN STATE SUMMARY (from sessions + canon)

### A) Player Character

- Name: Vaelor.
- Race: Human.
- Level/class: level 2, class `Unawakened`, subclass `null`.
- HP/resources:
  - HP 19, AC 12, proficiency +2.
  - Gold 19 SP.
  - No spell slots/spells/features/feats yet.
- Bloodline/regency:
  - Bloodline exists but dormant/unawakened; abilities locked.
  - Regency exists but locked; points 0; no holdings.
- Notable traits/flags:
  - `being_watched: true`.
  - Note in flags confirms organized surveillance targeting Vaelor (from Session 002).
- Inventory highlights:
  - worn blade, tattered cloak, simple meal, bloodstained scrap with crescent-and-dagger sigil.
- Current location:
  - Canon says `Resistance base (Greyhaven cellar)`.
  - Session 003 narrative says party exited Greyhaven and is on southeast road.
  - Status: `UNCERTAIN` location mismatch pending CK reconciliation.

### B) Current Situation

- Party composition currently active in narrative: Vaelor + Garrik + Mirelle + Tomas (+ Elira in planning/possibly attached during departure beats).
- Last narrated state (Session 003): road party passed southeast gate under missionary cover after scrutiny and began outbound travel.
- Core objective:
  - evade/understand surveillance network tracking Vaelor,
  - expand resistance influence via southeast missionary/recruitment cover,
  - identify recipients/sender chain behind intercepted note (including Halwen lead).
- Active threats:
  - organized surveillance and possible containment protocol,
  - city guard recognition risk after gate interaction,
  - unclear command structure behind hunter network.

### C) Known NPCs (important)

- `garrik` — Garrik:
  - Role: resistance cell leader/logistics-focused dwarf.
  - Relationship: cautious ally, operational planner.
  - Last seen: Session 003 departure scenes.
  - Key facts: endorsed split-cell strategy; handles routes/fallbacks.
- `mirelle` — Mirelle:
  - Role: operative/analyst/tradecraft specialist.
  - Relationship: early rescuer + trusted planner.
  - Last seen: Session 003 departure scenes.
  - Key facts: opened/resealed intercepted note; prepared disguises.
- `tomas` — Tomas:
  - Role: courier/social deception operative.
  - Relationship: selected by Vaelor for recipient-probe operation.
  - Last seen: Session 003 planning/departure scenes.
  - Key facts: delivered bait rumor + letter; helped expose Halwen link.
- `elira` — Elira:
  - Role: shadow support/extraction operative.
  - Relationship: professional ally.
  - Last seen: Session 003 planning scenes (narratively present in group planning).
  - Key facts: tracked exfil risk; likely candidate for Greyhaven-side network work.
- `halwen` — Halwen:
  - Mentioned in session logs as recipient-chain name overheard by Vaelor.
  - Not indexed as entity file.
  - Role/title unknown.
  - Status: `UNCERTAIN` identity/importance unresolved.

### D) Known Locations (important)

- `resistance-cellar` — hidden safehouse under shuttered bakery.
  - Why it matters: base of operations for Sessions 001-003 planning.
  - Last visited: Session 003 Scene 11 departure.
- `the-crooked-lantern` — tavern intel node.
  - Why it matters: Vaelor’s first resistance contact path via Mirelle.
  - Last visited: Session 001.
- `tanners-shack` — execution-site anchor.
  - Why it matters: start of campaign survival event.
  - Last visited: Session 001 opening.
- `greyhaven-outskirts` — broader starting area.
  - Why it matters: escape, early clues, patrol pressure environment.
  - Last visited: Session 001.
- Southeast road / first village target:
  - Exists narratively in Session 003 travel.
  - No persistent location entity yet.
  - Status: `UNCERTAIN` exact first stop unresolved.

### E) Known Items (important)

- `bloodstained-scrap` — bloodstained cloth with crescent-and-dagger mark.
  - Significance: key clue tied to rescuers/shadow network/resistance symbolism.
  - Holder: Vaelor (in canon inventory).

### F) Factions / Reputation

- `resistance` faction:
  - Active local cell in Greyhaven.
  - Vaelor functionally trusted for operations but still within cautious tradecraft culture.
- `city_guard` faction:
  - on high alert.
  - likely has descriptive memory of departing road party/gate interaction.
- Reputation fields in `character.json` are largely unpopulated numerically (`global: 0`, empty faction/npc maps).
- Political framing:
  - campaign positioned against organized surveillance authority,
  - resistance considering split-cell + recruitment in anti-government villages.

### G) Timeline Highlights (chronological)

- Session 000 premise sets tone: Vaelor survived execution in Greyhaven; bloodline dormant.
- Session 001:
  - escape from execution aftermath;
  - finds crescent-and-dagger bloodstained scrap;
  - reaches Crooked Lantern, then resistance cellar via Mirelle;
  - supports interception mission as distraction;
  - resistance retrieves documents;
  - milestone progression grants level 2; first bloodline sign logged.
- 2026-02-24:
  - art suggestions/copies for Garrik, Mirelle, resistance cellar, Tomas, Elira; assets now rendered in index.
- Session 002:
  - intercepted sealed note opened;
  - confirms watchers expected possible Vaelor survival and prioritized network exposure;
  - anomalous-sign monitoring + possible containment language introduced;
  - recipient-first deception using Tomas + Vaelor disguise;
  - overheard “Halwen” and west-post dispatch reaction.
- Session 002 end:
  - split-cell strategy discussed in principle;
  - southeast movement, cover identities, comms still pending.
- Session 003:
  - planning finalized around missionary cover, balanced comms failure doctrine, joint route planning;
  - departure timed around guard shift fatigue;
  - tense gate conversation resolved;
  - party exits Greyhaven and starts southeast road phase.

### H) Open Threads (priority order)

1. Identify Halwen (role/title, chain position).
2. Identify sender/authority behind intercepted note and “containment” language.
3. Determine whether northwest horse-theft bait materially redirected search resources.
4. Finalize/verify active whisper-network protocol details in Greyhaven (codes, dead drops, fallback).
5. Confirm exact southeast destination(s), allies, and first contact village.
6. Determine whether gate staff follow up on Vaelor’s Veiled Guard phrasing and party departure.
7. Resolve spiritual uncertainty: Vaelor’s perceived divine silence vs supernatural influence.
8. Clarify current canonical location and party composition after Session 003 travel events (`UNCERTAIN` persistence gap).

## SECTION 8 — SESSION INDEX (quick reference)

- `sessions/000-campaign-premise.md`
  - Defines campaign tone, persistence rules, and starting assumptions.
  - Establishes Vaelor execution-survivor setup + dormant bloodline.

- `sessions/001-session.md`
  - Long mixed-format log with early guided prompts + narrative progression from escape to resistance mission.
  - Includes milestones and level-up to 2.
  - Contains multiple ledger blocks with some internal historical inconsistency wording; final summary aligns with canon state (HP 19, gold 19, inventory includes scrap).

- `sessions/002-session.md`
  - Structured scene format with recap bullets, entities, dice, deltas/intents.
  - Core content: intercepted note analysis, surveillance revelation, recipient-chain probe, Halwen lead, split-cell planning.
  - Marked `Status: CLOSED`.

- `sessions/003-session.md`
  - Structured scenes focused on route/comms/cover decisions and departure execution.
  - Ends with road party outside Greyhaven under missionary cover.
  - Includes narrative closure + ledger summary (“No mechanical deltas”).
  - Header still says `Status: ACTIVE`.

### Active session + anomalies

- `canon/time.json` currently reports:
  - `session_status: "closed"`,
  - `active_session_number: null`,
  - `last_finalized_session_number: 3`.
- Therefore active session per canon lifecycle: none (`closed` state after Session 003).
- Anomalies:
  - `sessions/003-session.md` header remains `Status: ACTIVE` while canon time is closed.
  - `canon/timeline.md` contains a malformed line embedding Session 003 header text rather than clean timeline bullet.
  - `character.location` still resistance cellar despite Session 003 travel beyond city gate.
  - `snapshots/session-003-snapshot.json` time block still reflects pre-close active state.
  - Session 003 thread/timeline intents in scene blocks appear under-applied to `open-threads.md`.

## SECTION 9 — CURRENT RISKS / BOTTLENECKS

### Likely slow-response causes

- Multi-agent turn pipeline can be chat-heavy (ND + SS every turn; plus ME/CK/WS/CB/DE as triggered).
- Session and canon continuity depend on structured parsing of markdown scene blocks; parsing brittleness increases maintenance overhead.
- Art metadata writes update multiple files (`entity md`, local index, `canon/image-index`, `images/image-index`, world/timeline/open-threads), increasing I/O and sync complexity.

### Likely failure points

- Session lifecycle mismatch:
  - `time.json` says closed while latest session file remains ACTIVE.
- Canon drift from narrative:
  - travel/location changes can remain unapplied if not captured as explicit deltas.
- Parser sensitivity:
  - `end_session.py` relies on specific scene header/field patterns; formatting variations can skip intent extraction.
- Duplicate image index sources:
  - `canon/image-index.json` and `images/image-index.json` can diverge.
- Partial command implementation:
  - `validate`, `status`, `checkpoint/apply` mostly doc/workflow-level rather than script-enforced.
- Legacy artifacts:
  - session 001 mixed style + repeated ledger blocks complicate automated reconciliation confidence.

### Recommendations (minimal diffs only)

- Normalize session close state:
  - when finalizing, update latest session header line to `Status: CLOSED` to match `time.json`.
- Harden reconciliation:
  - enforce strict Session Scribe schema for all scenes and fail loudly if key fields are missing.
- Apply explicit location/canon deltas for major travel:
  - capture location shifts in `Mechanical deltas`/canon intents so CK can persist reliably.
- Consolidate or designate one authoritative image index:
  - either keep both with deterministic sync rules or retire one to avoid drift.
- Clean malformed timeline entry and backfill missing Session 003 thread updates from scene intents.


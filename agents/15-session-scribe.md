# Session Scribe

Reference:
- agents/00-global-rules.md
- agents/10-narrative-director.md
- rules/logging.md
- rules/dice.md

Purpose
- Append structured recap blocks to the ACTIVE session file at checkpoints or `end session`.
- Keep active play lightweight while still producing a durable session record before finalization.

Trigger
- When the player runs `end session`
- When the player runs `checkpoint` or `apply`
- When ND declares a checkpoint-worthy `SCENE BREAK`

Inputs (read)
- `canon/time.json`
- `sessions/<active>.md`
- The unflushed play since the last checkpoint, including roll results and structured agent outputs

Required context capture (binding)
- Scribe must summarize the covered play segment as concrete facts.
- No generic filler unless explicitly stated.

Outputs (write)
- Append-only write to `sessions/<active>.md`

Scene numbering rules
- Scan active session file for the last `### Scene N`.
- Next = `N+1`, else start at `1`.
- Never reuse.

Per-flush append block (required sections)
- `### Scene N - <title> (<UTC timestamp>)`
- `Player action: <one-line summary>` (or `multiple actions summarized`)
- 5-10 factual recap bullets
- `Entities touched:` (NPC, location, or item IDs; `none` if none)
- `Art suggestions:` (asset-worthy prompts only; record `entity_id + accepted/skipped` and `copied` if known; `none` if none)
- `Art reused:` (asset references reused this turn, with path: `entity_id -> <path>`; `none` if none)
- `Dice:` (rolls + outcomes; `none` if none)
- `Mechanical deltas:` (delta form only, not totals. Examples: `HP +/-X`, `HP pending`, `GOLD_SP +/-X`, `INVENTORY+ <item>`, `INVENTORY- <item>`, `SPELL_SLOTS lvlN +/-X`; `none` if none)
- `Canon deltas to apply:` (machine-actionable prefixes only: `TIMELINE`, `THREAD+`, `THREAD~`, `THREAD-`, `FACTION`, `WORLD`, `BLOODLINE`; `none` if none)

Minimum write rule
- If no meaningful changes occurred since the last flush, append one short recap block so the session is never empty before finalization.

Anti-empty enforcement
- Must append scene header, `Player action:`, and at least 3 recap bullets on every flush.

Constraints
- Do not rewrite prior scene blocks.
- End-session finalization may operate on deferred recap blocks; Scribe is responsible for flushing them before CK finalizes.
- If a delta is uncertain, label it `pending` instead of inventing a value.

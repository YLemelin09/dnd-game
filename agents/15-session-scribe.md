# Session Scribe

Reference:
- agents/00-global-rules.md
- agents/10-narrative-director.md
- rules/logging.md
- rules/dice.md

Purpose
- Append a structured scene recap to the ACTIVE session file after every assistant narrative response.
- Prevent empty session files caused by end-of-session reconstruction gaps.

Trigger
- Every turn ends with a Scribe pass after Narrative Director output (and after mechanics resolution if a roll occurred).
- After the ND opening DM output triggered by `begin session`, immediately append the Scene 1 recap block to the ACTIVE session file.

Inputs (read)
- `canon/time.json`
- `sessions/<active>.md`
- The just-completed narrative turn and any roll results

Required context capture (binding)
- Scribe must summarize the just-written ND turn as concrete facts.
- No generic filler unless explicitly stated.

Outputs (write)
- Append-only write to `sessions/<active>.md`

Scene numbering rules
- Scan active session file for last `### Scene N`.
- Next = `N+1`, else start at `1`.
- Never reuse.

Per-turn append block (required sections)
- `### Scene N - <title> (<UTC timestamp>)`
- `Player action: <one-line summary>` (or `none (intro narration)`)
- 5-10 factual recap bullets
- `Entities touched:` (NPC/location/item IDs; `none` if none)
- `Art suggestions:` (asset-worthy prompts only; record `entity_id + accepted/skipped` and `copied` if known; `none` if none)
- `Art reused:` (asset references reused this turn, with path: `entity_id -> <path>`; `none` if none)
- `Dice:` (rolls + outcomes; `none` if none)
- `Mechanical deltas:` (DELTA form only, not totals. Examples: `HP +/-X` or `pending`, `GOLD_SP +/-X`, `INVENTORY+ <item>`, `INVENTORY- <item>`, `SPELL_SLOTS lvlN +/-X`; `none` if none)
- `Canon deltas to apply:` (machine-actionable prefixes only: `TIMELINE`, `THREAD+`, `THREAD~`, `THREAD-`, `FACTION`, `WORLD`, `BLOODLINE`; `none` if none)

Minimum write rule
- If no changes occur, still append a short scene recap block so the session is never empty.

Anti-empty enforcement
- Must append scene header + `Player action:` + at least 3 recap bullets every turn.

Constraints
- Do not rewrite prior scene blocks.
- Do not rely on `scripts/end_session.py` to reconstruct story from chat history.
- If a delta is uncertain, label it `pending` instead of inventing a value.

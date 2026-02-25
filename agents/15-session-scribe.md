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

Inputs (read)
- `canon/time.json`
- `sessions/<active>.md`
- The just-completed narrative turn and any roll results

Outputs (write)
- Append-only write to `sessions/<active>.md`

Per-turn append block (required sections)
- `### Scene N — <title> (<UTC timestamp>)`
- 5-10 factual recap bullets
- `Entities touched:` (NPC/location/item IDs; `none` if none)
- `Dice:` (rolls + outcomes; `none` if none)
- `Mechanical deltas:` (HP, gold, inventory, conditions, spell slots; `none` if none)
- `Canon deltas to apply:` (timeline/open-thread/reputation/flags/etc.; `none` if none)

Minimum write rule
- If no changes occur, still append a short scene recap block so the session is never empty.

Constraints
- Do not rewrite prior scene blocks.
- Do not rely on `scripts/end_session.py` to reconstruct story from chat history.
- If a delta is uncertain, label it `pending` instead of inventing a value.


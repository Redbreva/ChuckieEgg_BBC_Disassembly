# Mechanics & Audio — BBC Micro *Chuckie Egg*

## Harry Physics (`update_harry`)
- **Spawn:** pixel `(60, 32)` (`&3C, &20`), board cell `(7, 2)`, facing right (`1`), `harry_state = 0` (`on_wall`).
- **Death Floor:** falling below `harry_y < 17` (`&11`) sets death.
- **States:**
  - `0` (`on_wall`): walks left/right, climbs up/down if aligned on a ladder cell, or enters jump (`2`).
  - `1` (`on_ladder`): climbs up/down ladders, steps off onto adjacent walls, or jumps off.
  - `2` (`in_jump`): fixed arc driven by `harry_fall_scaled_vy` and `harry_fall_facing`; **bounces horizontally** off solid walls (`dx = -dx`).
  - `3` (`falling`): drops `-1 px/tick` for `vy < 4` (keeping horizontal momentum), then accelerates straight down up to `-3 px/tick` until landing on a wall or falling below `y = 17`.
  - `4` (`on_lift`): rides whichever vertical lift caught Harry; jumping exits to state `2`, walking off the lift width (`[lift_x - 1, lift_x + 9]`) drops into state `3`.

## Alternating Vertical Lifts (`update_lift`)
- Present on Scenarios `2, 3, 4, 5, 6` (Levels `3, 4, 5, 6, 7`).
- Two `16×4` platforms at `lift_x = cell_x * 8`, starting at `lift_y1 = 8` (`&08`) and `lift_y2 = 90` (`&5A`).
- Each tick, `lift_alternator` toggles so **one lift moves `+2 px` per frame**, wrapping from `y = 224` (`&E0`) back to `y = 6` (`&06`).

## Scoring, Timer & Extra Lives
- **Egg pickup:** `min(10, (level_number >> 2) + 1) × 100` pts (`100` on L1–4, `200` on L5–8, `300` on L9–12, capped at `1,000` from L37+).
- **Grain pickup:** **`50` pts** and sets `clock_stop_timer = 20` ticks (freezing bonus countdown).
- **Initial level bonus:** `min(9, level_number + 1) × 1,000` (`1,000` on L1 up to `9,000` on L9+).
- **Bonus clear countdown:** adds **`10` pts** per tick until zero (`sound4`).
- **Lives:** **`5`** starting lives per player; **`+1` extra life every `10,000` points** (`add_to_score` increments `extra_life_flag` on digit 3 carry/increment).

## Enemy AI & Hitboxes (`hit_test_birds`)
- **Hens (up to 5):** move orthogonally between cell centers (`state 0` chooses direction, `state 1` moves between cells) and stop to eat grain piles (`states 2 → 4 → 8 → 16`, clearing the grain cell).
- **Mother Duck:** sits caged at `(0, 220)` during Round 0 (Levels 1–8), then breaks free at `(4, 204)` from Round 1 (Level 9+) onward and chases Harry directly through walls and ladders.
- **Exact Hitboxes:**
  - Hen vs Harry: `|cx - hx| <= 5` and `-13 <= (cy - 1 - hy) <= 15`.
  - Duck vs Harry: `|dx + 4 - hx| <= 5` and `-13 <= (dy - 5 - hy) <= 15`.

## BBC Micro Audio (`OSWORD 7` / `OSWORD 8`, `data/audio.json`)
- **Envelopes 1–3:** defined via `OSWORD 8` at startup (short click/sweep for footsteps & pickups, sustained decay for `dead_tune`).
- **Sound templates:**
  - `sound1` (motion, ch `&13`, env `1`, dur `1`): walk `&64`, ladder `&96`, jump up `&96 + 2*vy`, jump down `&BE - 2*vy`, fall `&6E - 2*vy`.
  - `sound2` (`dead_tune`, ch `&03`, env `2`): 16-note descending death melody.
  - `sound3` (pickup, ch `&10`, env `3`, dur `4`): egg pitch `&06`, grain pitch `&05`.
  - `sound4` (bonus tick, ch `&10`, env `1`, pitch `&04`, dur `1`): played every 50 bonus points on level clear.

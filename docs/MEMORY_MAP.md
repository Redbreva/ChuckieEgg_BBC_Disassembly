# Memory Map — BBC Micro *Chuckie Egg*

| Range | Symbol(s) | Purpose |
|---|---|---|
| `&0000–&001F` | `interval_time`, `clock_stop_timer`, `timer_2..0` | 100 Hz interval timer workspace, grain freeze countdown, 3-digit timer |
| `&0020–&002F` | `player_lives`, `player_levels`, `current_score` | Lives (`&20–&23`), level index (`&24–&27`), active 8-digit decimal score (`&28–&2F`) |
| `&0030–&003F` | `duck_*`, `current_chicken`, `chicken_speed`, `egg_remaining_count`, `bonus_3..1`, `extra_life_flag`, `score_x_position` | Duck kinematics, bird speed/cycle, remaining eggs, 3-digit bonus, extra life flag |
| `&0040–&004F` | `harry_*`, `round_number`, `player_data_index`, `dead_flag` | Harry position, board/cell coords, velocity, sprite, state (`0–4`), facing, round |
| `&0050–&005F` | `level_number`, `scenario_*`, `wall_count`, `ladder_count`, `lift_*`, `grain_count`, `chicken_count`, `player*` | Active scenario pointer/counts, vertical lift state, multiplayer counts |
| `&0060–&0069` | `key_press_bits`, `key_*`, `rand1..4` | Current input bitmask, customizable scan codes, 32-bit LFSR RNG |
| `&0070–&007F` | `screen_*`, `sprite_*` | MODE 2 blitter pointers & left-pixel colour mask |
| `&0080–&008F` | `param`, `loop_counter`, scratch | Temporary per-routine zero-page workspace |
| `&0400–&0422` | `chicken_*` | Parallel arrays for up to 5 chickens (`xs`, `ys`, `board_xs`, `board_ys`, `states`, `sprite_indices`, `directions`) |
| `&0430–&04CF` | `highscore_table` | 10 × 16-byte entries (8 decimal digits + ASCII name), seeded with `"A&F"` / `1,000` |
| `&0500–&05FF` | `player_score`, `player_level_bonus`, `player_egg_flags`, `player_grain_flags` | 4 × 64-byte player state blocks |
| `&0600–&07F3` | `board_page1`, `board_page2` | `20 × 25` (`500`-byte) logical tile grid |
| `&0900–&10FF` | (relocated code) | Key selection, strings, and routines moved out of screen RAM at startup |
| `&1100–&2FFF` | main program | Core game loop, scenarios, 54 sprites, AI, audio, entry point |
| `&3000–&7FFF` | MODE 2 screen RAM | 20 KB video memory (`160 × 256`, 2 pixels/byte) |

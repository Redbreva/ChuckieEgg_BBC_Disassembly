# Architecture — BBC Micro *Chuckie Egg* (1983)

**Chuckie Egg** on the BBC Micro Model B was ported by **Doug Anderson** (**A&F Software**, 1983) from **Nigel Alderton**'s original ZX Spectrum release. Source reference: [`mungre/chuckie`](https://github.com/mungre/chuckie) (byte-exact disassembly of `bbcmicro.co.uk/game.php?id=25`).

## Startup & Relocation
1. `entry_point` calls `one_time_init`, relocating `&3000–&37FF` down to `&0900–&10FF` (`download_memory_loop`) before clearing video RAM for the 20 KB MODE 2 screen (`&3000–&7FFF`).
2. Switches to **MODE 2** (`VDU 22, 2`), sets text cursor off, defines default keys (`Z/X/*/?/Return` equivalent scan codes in `key_left/right/up/down/jump`), initializes the 10-entry high score table (`"A&F"`, `1,000`), defines **SOUND envelopes 1–3** (`OSWORD 8`), and programs all 16 logical palette entries via `VDU 19` (`palette_table`).

## Main Loop (`entry_point`)
- **Carousel:** Alternates between the big `CHUCKIE EGG` banner + High Scores, a randomly chosen live level preview, and the key-bindings screen. Pressing `S` starts player selection (`1`–`4`); pressing `K` runs `select_keys` with BBC keyboard-matrix clash detection.
- **Per-Life / Per-Level Loop (`game_loop`):**
  1. `test_keys` → fills `key_press_bits` (`1=R, 2=L, 4=D, 8=U, 16=Jump, 128=Esc+H`).
  2. `update_harry` → physics state machine (`0..4`), egg/grain pickups.
  3. `harry_motion_noises` → footsteps, ladder ticks, jump/fall pitch sweeps.
  4. `update_lift` → alternates moving lift 1 and lift 2 by `+2` px.
  5. `update_birds_timers` → moves hens (and duck if loose), updates bonus timer.
  6. `check_extra_lives` → awards extra life on 10,000s carry.
  7. `hit_test_birds` → sets `dead_flag` on hen/duck collision.
  8. `wait_for_interval_timer` → syncs tick to BBC 100 Hz interval timer (`>= 3` cs → **~33.3 Hz**).
- **Level Clear:** When `egg_remaining_count == 0`, counts down remaining bonus adding **`10` pts** per tick (ticking `sound4`), advances `level_number`, and re-initializes the next scenario/round.
- **Death & Game Over:** Plays `dead_tune`, decrements `player_lives[player]`, rotates to the next living player in 2–4 player games, and invokes `check_highscore` when a player loses their last life.

## 4-Player State Blocks (`&0500–&05FF`)
Up to 4 players share the same game code via 64-byte per-player records indexed by `player_data_index = player * 64`. Each record preserves score (8 decimal digits), level bonus digits, collected egg flags (`player_egg_flags`), and eaten grain flags (`player_grain_flags`).

## Round Progression (`init_level_state` / `init_mobile_things`)
| Round | Levels | Duck | Chickens | `chicken_speed` |
|---|---|---|---|---|
| 0 | 1–8 | Caged | Scenario base (`2`–`4`) | `8` (slower) |
| 1 | 9–16 | **Loose** | **`0`** (duck alone!) | `8` |
| 2 | 17–24 | **Loose** | Scenario base (`2`–`4`) | `8` |
| 3 | 25–32 | **Loose** | **Always `5`** | `8` |
| 4+ | 33+ | **Loose** | **Always `5`** | **`5`** (faster!) |

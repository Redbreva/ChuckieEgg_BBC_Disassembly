# Graphics & Levels — BBC Micro *Chuckie Egg*

## MODE 2 4-Plane XOR Palette Trick
Although BBC Micro **MODE 2** gives `160 × 256` pixels at 16 logical colours (2 pixels per byte), Doug Anderson restricts the scene to **4 visible colours** (`Black`, `Green`, `Magenta`, `Yellow`, `Cyan` — 5 including background!) by assigning hardware bitplanes cleanly inside `palette_table`:

| Logical | Left Pixel Mask | Physical Colour | Usage |
|---|---|---|---|
| `0` | `&00` | Black (`0,0,0`) | Background |
| `1` | `&02` | **Yellow** (`255,255,0`) | Eggs, lifts, `CHUCKIE EGG` banner |
| `2` | `&08` | **Magenta** (`255,0,255`) | Ladders, grain piles, HUD labels/digits |
| `3` | `&0A` | **Green** (`0,255,0`) | Brick platforms / walls |
| `4–7` | `&20` (+`&00..&0A`) | **Yellow** (`255,255,0`) | Harry, duck, cage, life markers (bitplane 2) |
| `8–11` | `&80` (+`&00..&0A`) | **Cyan** (`0,255,255`) | Hens / ostriches (bitplane 3) |
| `12–15` | `&A0` (+`&00..&0A`) | **Yellow** (`255,255,0`) | Harry + hen overlap |

Because every sprite in `sprites.basm` is stored as a **1-bpp monochrome bitmask**, `draw_sprite` simply XORs `sprite_colour_mask_left` (right-shifted by 1 bit for odd X columns) directly into screen RAM — moving Harry or any hen over ladders, walls, or eggs requires **zero erase buffers** and produces **zero Spectrum colour clash**.

## Sprite Catalogue (`54` Bitmaps in `data/sprites.json`)
- **Tiles (`1–5`):** `tile_wall` (`8×8`), `tile_ladder` (`8×8`), `tile_egg` (`8×8`), `tile_grain` (`8×8`), `tile_lift` (`16×4`).
- **Hen-House Harry (`6–14`):** 3 right-walk frames (`8×16`), 3 left-walk frames (`8×16`), 3 climb frames (`8×18`).
- **Mother Duck & Cage (`15–20`):** 4 flying frames (`16×24`: right/left × wing down/up), `cage_with_duck` (`24×48`), `cage_empty` (`24×48`).
- **Hens / Ostriches (`21–30`):** 2 right, 2 left, 2 climb (`8×20`/`8×22`), 4 pecking/eating (`16×20`).
- **HUD & Digits (`31–47`):** digits `0–9` (`8×7`), `SCORE`, blank bar, `PLAYER`, `LEVEL`, `BONUS`, `TIME`, life pip (`8×3`).
- **Title Banner (`48–54`):** giant `C H U K I E G` (`16×30`, reused to spell `CHUCKIE EGG`).

## The 8 Classic Scenarios (`data/levels.json`, `assets/all_levels.png`)
Every scenario expands onto a **`20 × 25` cell board** (`y = 0` bottom .. `y = 24` top) with **exactly 12 eggs**:

| Scenario | Levels | Walls | Ladders | Lift X (cells) | Grain Piles | Base Chickens |
|---|---|---|---|---|---|---|
| 0 | 1, 9, 17… | 13 | 4 | — | 10 | 2 |
| 1 | 2, 10, 18… | 13 | 8 | — | 7 | 3 |
| 2 | 3, 11, 19… | 24 | 7 | `5` | 10 | 3 |
| 3 | 4, 12, 20… | 26 | 5 | `11` | 6 | 4 |
| 4 | 5, 13, 21… | 17 | 9 | `16` | 13 | 4 |
| 5 | 6, 14, 22… | 16 | 6 | `9` | 9 | 4 |
| 6 | 7, 15, 23… | 23 | 7 | `18` | 4 | 3 |
| 7 | 8, 16, 24… | 15 | 6 | — | 16 | 3 |

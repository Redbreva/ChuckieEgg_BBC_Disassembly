# Chuckie Egg — BBC Micro (1983) Annotated Reference Disassembly

Verified, self-contained technical reference for **Chuckie Egg** on the **BBC Micro Model B** — **Doug Anderson / A&F Software (1983)**, ported from Nigel Alderton's ZX Spectrum original. Built as the Step -1 reference source for a native macOS port.

- **Upstream source:** [`mungre/chuckie`](https://github.com/mungre/chuckie) (byte-exact BeebAsm disassembly of [`bbcmicro.co.uk/game.php?id=25`](http://www.bbcmicro.co.uk/game.php?id=25)).
- **No raw ROM/binary dumps:** `upstream/` contains text `.basm` disassembly files only (`src/CH_EGG.bin` is intentionally omitted).

## Extracted Assets

### All 8 Classic Scenarios (Exact MODE 2 Render)
![All 8 Chuckie Egg Levels](assets/all_levels.png)

### All 54 Decoded Sprites & Tiles (4-Plane XOR Palette)
![Chuckie Egg Sprite Sheet](assets/sprite_sheet.png)

## Repository Layout

| Path | Contents |
|---|---|
| `upstream/` | Unmodified `.basm` source files from `mungre/chuckie` + `UPSTREAM_README.md` |
| `disassembly/chuckie_annotated.asm` | Annotated disassembly with subsystem headers (100% of original 6502 lines verified intact) |
| `tools/parse_chuckie.py` | Pure Python 3 stdlib BeebAsm parser (`sprites.basm`, `scenes.basm`, `palette_table`, audio) |
| `tools/extract_all.py` | Exports `data/*.json` + pixel-accurate MODE 2 PNGs (`assets/sprites/`, `assets/levels/`) |
| `tools/annotate_disassembly.py` | Generates `disassembly/chuckie_annotated.asm` and verifies zero altered/dropped instructions |
| `data/` | `manifest.json`, `palette.json`, `sprites.json`, `levels.json`, `constants.json`, `audio.json` |
| `assets/` | `sprite_sheet.png`, `all_levels.png`, 54 individual sprites, 8 individual level maps |
| `docs/` | [ARCHITECTURE.md](docs/ARCHITECTURE.md), [MEMORY_MAP.md](docs/MEMORY_MAP.md), [GRAPHICS_AND_LEVELS.md](docs/GRAPHICS_AND_LEVELS.md), [MECHANICS_AND_AUDIO.md](docs/MECHANICS_AND_AUDIO.md), [SPECTRUM_COMPARISON.md](docs/SPECTRUM_COMPARISON.md) |

## Reproducing All Exports

Pure Python 3 standard library only (zero external packages):

```zsh
python3 tools/extract_all.py
python3 tools/annotate_disassembly.py
```

## Key Verified Facts

- **Screen mode:** BBC Micro **MODE 2** (`160×256`, 2 pixels/byte) using a **4-bitplane XOR palette trick** so Harry/Duck (`&20`) and Hens (`&80`) glide over Green walls (`&0A`), Magenta ladders/grain (`&08`), and Yellow eggs/lifts (`&02`) with zero colour clash.
- **Board:** `20 × 25` cell grid (`&0600–&07F3`), `y = 0` bottom to `y = 24` top, 12 eggs per scenario, alternating vertical lifts on Scenarios 2–6 (Levels 3–7).
- **Round progression:** Round 0 (L1–8, duck caged) → Round 1 (L9–16, duck loose, **0 chickens**) → Round 2 (L17–24, duck + base chickens) → Round 3 (L25–32, duck + 5 chickens) → Round 4+ (L33+, duck + 5 **fast** chickens, speed `5` vs `8`).
- **Scoring & lives:** `5` starting lives (up to 4 players), extra life every `10,000` pts, eggs `min(10, (level >> 2) + 1) × 100` pts, grain `50` pts + `20`-tick bonus clock freeze, high scores seeded `"A&F"` / `1,000`.

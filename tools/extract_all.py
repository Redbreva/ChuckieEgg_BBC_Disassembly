#!/usr/bin/env python3
"""
Exports all verified BBC Micro Chuckie Egg data (JSON) and pixel-accurate MODE 2
PNGs (sprite sheet, individual sprites, all 8 level maps, and 4x2 level overview)
from upstream/*.basm (mungre/chuckie).

Pure Python 3 standard library only (zero external dependencies).
"""

from __future__ import annotations

import hashlib
import json
import struct
import zlib
from pathlib import Path
from typing import Dict, List, Tuple

from parse_chuckie import (
    BBC_PHYSICAL_RGB,
    CHUCKIE_MODE2_LOGICAL_TO_PHYSICAL,
    ROOT,
    UPSTREAM,
    parse_audio,
    parse_palette,
    parse_scenarios,
    parse_sprites,
)

DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
SPRITES_OUT = ASSETS_DIR / "sprites"
LEVELS_OUT = ASSETS_DIR / "levels"

# Human-friendly semantic names mapped strictly to bmp_1..bmp_54 from chuckie.basm
SPRITE_NAMES: Dict[int, str] = {
    1: "tile_wall",
    2: "tile_ladder",
    3: "tile_egg",
    4: "tile_grain",
    5: "tile_lift",
    6: "harry_walk_right_0",
    7: "harry_walk_right_1",
    8: "harry_walk_right_2",
    9: "harry_walk_left_0",
    10: "harry_walk_left_1",
    11: "harry_walk_left_2",
    12: "harry_climb_0",
    13: "harry_climb_1",
    14: "harry_climb_2",
    15: "duck_fly_right_down",
    16: "duck_fly_right_up",
    17: "duck_fly_left_down",
    18: "duck_fly_left_up",
    19: "cage_with_duck",
    20: "cage_empty",
    21: "chicken_right_0",
    22: "chicken_right_1",
    23: "chicken_left_0",
    24: "chicken_left_1",
    25: "chicken_climb_0",
    26: "chicken_climb_1",
    27: "chicken_eat_right_0",
    28: "chicken_eat_right_1",
    29: "chicken_eat_left_0",
    30: "chicken_eat_left_1",
    31: "digit_0",
    32: "digit_1",
    33: "digit_2",
    34: "digit_3",
    35: "digit_4",
    36: "digit_5",
    37: "digit_6",
    38: "digit_7",
    39: "digit_8",
    40: "digit_9",
    41: "hud_score",
    42: "hud_blank",
    43: "hud_player",
    44: "hud_level",
    45: "hud_bonus",
    46: "hud_time",
    47: "hud_life",
    48: "banner_C",
    49: "banner_H",
    50: "banner_U",
    51: "banner_K",
    52: "banner_I",
    53: "banner_E",
    54: "banner_G",
}

# Verified logical colour index assigned by chuckie.basm sprite_colour_mask_left
SPRITE_LOGICAL_COLOUR: Dict[int, int] = {
    1: 3,   # Green (&0A)
    2: 2,   # Magenta (&08)
    3: 1,   # Yellow (&02)
    4: 2,   # Magenta (&08)
    5: 1,   # Yellow (&02)
    6: 4, 7: 4, 8: 4, 9: 4, 10: 4, 11: 4, 12: 4, 13: 4, 14: 4, # Yellow (&20)
    15: 4, 16: 4, 17: 4, 18: 4, 19: 4, 20: 4,                  # Yellow (&20)
    21: 8, 22: 8, 23: 8, 24: 8, 25: 8, 26: 8, 27: 8, 28: 8, 29: 8, 30: 8, # Cyan (&80)
    31: 2, 32: 2, 33: 2, 34: 2, 35: 2, 36: 2, 37: 2, 38: 2, 39: 2, 40: 2, # Magenta (&08)
    41: 2, 42: 2, 43: 2, 44: 2, 45: 2, 46: 2,                  # Magenta (&08)
    47: 4,                                                     # Yellow (&20)
    48: 1, 49: 1, 50: 1, 51: 1, 52: 1, 53: 1, 54: 1,          # Yellow (&02)
}


def write_png(path: Path, width: int, height: int, pixels_rgb: bytearray) -> None:
    """Minimal pure-Python RGBA/RGB PNG writer."""
    def chunk(ctype: bytes, data: bytes) -> bytes:
        c = ctype + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw.extend(pixels_rgb[y * stride : (y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")
    path.write_bytes(png)


def sprite_rgb(logical: int) -> Tuple[int, int, int]:
    return BBC_PHYSICAL_RGB[CHUCKIE_MODE2_LOGICAL_TO_PHYSICAL[logical]][1]


def blit_sprite(
    canvas: bytearray,
    cw: int,
    ch: int,
    bmp: dict,
    x0: int,
    y0: int,
    col: Tuple[int, int, int],
    scale_x: int = 1,
    scale_y: int = 1,
    xor_mode: bool = False,
) -> None:
    """Blit 1-bpp sprite onto RGB canvas (top-down coordinates)."""
    for sy, row in enumerate(bmp["rows"]):
        for sx, ch_bit in enumerate(row):
            if ch_bit != "1":
                continue
            for dy in range(scale_y):
                py = y0 + sy * scale_y + dy
                if not (0 <= py < ch):
                    continue
                for dx in range(scale_x):
                    px = x0 + sx * scale_x + dx
                    if not (0 <= px < cw):
                        continue
                    idx = (py * cw + px) * 3
                    if xor_mode:
                        canvas[idx] ^= col[0]
                        canvas[idx + 1] ^= col[1]
                        canvas[idx + 2] ^= col[2]
                    else:
                        canvas[idx] = col[0]
                        canvas[idx + 1] = col[1]
                        canvas[idx + 2] = col[2]


def render_scenario(sc: dict, bmps_by_idx: Dict[int, dict]) -> Tuple[int, int, bytearray]:
    """
    Render one exact 160x256 BBC Micro MODE 2 screen (aspect-corrected 2:1 -> 320x256).
    Y coordinates in BBC Chuckie Egg go upward from 0 at bottom to 255 at top!
    """
    W, H = 320, 256
    canvas = bytearray(W * H * 3)

    def y_to_top(bbc_y: int, h: int) -> int:
        # In calculate_screen_location: top pixel is at (255 - bbc_y)
        return max(0, min(H - 1, (255 - bbc_y)))

    # 1. Walls (green)
    wall_col = sprite_rgb(3)
    for w in sc["walls"]:
        y = w["y"]
        for x in range(w["x0"], w["x1"] + 1):
            blit_sprite(canvas, W, H, bmps_by_idx[1], x * 16, y_to_top(y * 8 + 7, 8), wall_col, scale_x=2, scale_y=1)

    # 2. Ladders (magenta)
    lad_col = sprite_rgb(2)
    for lad in sc["ladders"]:
        x = lad["x"]
        for y in range(lad["y0"], lad["y1"] + 1):
            blit_sprite(canvas, W, H, bmps_by_idx[2], x * 16, y_to_top(y * 8 + 7, 8), lad_col, scale_x=2, scale_y=1)

    # 3. Lifts (yellow, initial positions y1=8, y2=90)
    if sc["lift_x_cells"] is not None:
        lx = sc["lift_x_cells"] * 16
        lift_col = sprite_rgb(1)
        blit_sprite(canvas, W, H, bmps_by_idx[5], lx, y_to_top(8, 4), lift_col, scale_x=2, scale_y=1)
        blit_sprite(canvas, W, H, bmps_by_idx[5], lx, y_to_top(90, 4), lift_col, scale_x=2, scale_y=1)

    # 4. Eggs (yellow)
    egg_col = sprite_rgb(1)
    for egg in sc["eggs"]:
        blit_sprite(canvas, W, H, bmps_by_idx[3], egg["x"] * 16, y_to_top(egg["y"] * 8 + 7, 8), egg_col, scale_x=2, scale_y=1)

    # 5. Grain (magenta)
    grain_col = sprite_rgb(2)
    for gr in sc["grain"]:
        blit_sprite(canvas, W, H, bmps_by_idx[4], gr["x"] * 16, y_to_top(gr["y"] * 8 + 7, 8), grain_col, scale_x=2, scale_y=1)

    # 6. Caged duck top-left (cage at x=0, y=&DC=220; duck sprite at x=4, y=&CC=204)
    blit_sprite(canvas, W, H, bmps_by_idx[19], 0, y_to_top(220, 48), sprite_rgb(4), scale_x=2, scale_y=1)
    blit_sprite(canvas, W, H, bmps_by_idx[15], 4 * 2, y_to_top(204, 24), sprite_rgb(4), scale_x=2, scale_y=1)

    # 7. Base chickens (cyan)
    chk_col = sprite_rgb(8)
    for i in range(sc["chicken_count_base"]):
        ch = sc["chickens"][i]
        cx = ch["x"] * 8
        cy = ch["y"] * 8 + 20
        blit_sprite(canvas, W, H, bmps_by_idx[21], cx * 2, y_to_top(cy, 20), chk_col, scale_x=2, scale_y=1)

    # 8. Hen-House Harry spawn (x=&3C=60, y=&20=32, yellow)
    blit_sprite(canvas, W, H, bmps_by_idx[6], 60 * 2, y_to_top(32, 16), sprite_rgb(4), scale_x=2, scale_y=1)

    # 9. HUD bar top line (y=248)
    blit_sprite(canvas, W, H, bmps_by_idx[41], 0, y_to_top(248, 9), sprite_rgb(2), scale_x=2, scale_y=1)
    return W, H, canvas


def main() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SPRITES_OUT.mkdir(parents=True, exist_ok=True)
    LEVELS_OUT.mkdir(parents=True, exist_ok=True)

    table, bitmaps = parse_sprites()
    bmps_by_idx: Dict[int, dict] = {b["index"]: b for b in bitmaps.values()}
    scenarios = parse_scenarios()
    palette = parse_palette()
    audio = parse_audio()

    # 1. Export sprites.json + individual PNGs + sprite_sheet.png
    sprites_export = []
    for entry in table:
        idx = entry["index"]
        if idx == 0:
            continue
        bmp = bmps_by_idx[idx]
        name = SPRITE_NAMES[idx]
        lcol = SPRITE_LOGICAL_COLOUR[idx]
        sprites_export.append({
            "index": idx,
            "name": name,
            "bmp_label": entry["bmp"],
            "width": bmp["width"],
            "height": bmp["height"],
            "logical_colour": lcol,
            "physical_rgb": list(sprite_rgb(lcol)),
            "rows": bmp["rows"],
        })
        # Save individual 4x2 aspect-corrected sprite PNG (MODE 2 pixels are 2x wide)
        sx, sy = 4, 2
        sw, sh = bmp["width"] * sx, bmp["height"] * sy
        buf = bytearray(sw * sh * 3)
        blit_sprite(buf, sw, sh, bmp, 0, 0, sprite_rgb(lcol), scale_x=sx, scale_y=sy)
        write_png(SPRITES_OUT / f"{idx:02d}_{name}.png", sw, sh, buf)

    # Sprite contact sheet (9 cols x 6 rows)
    cols, rows = 9, 6
    cell_w, cell_h = 112, 112
    sheet_w, sheet_h = cols * cell_w, rows * cell_h
    sheet = bytearray(sheet_w * sheet_h * 3)
    for i in range(0, len(sheet), 3):
        sheet[i] = 18; sheet[i + 1] = 20; sheet[i + 2] = 28
    for pos, sp in enumerate(sprites_export):
        r, c = pos // cols, pos % cols
        ox, oy = c * cell_w, r * cell_h
        # Draw dark inner frame so black outlines/edges stay crisp
        for y in range(oy + 6, oy + cell_h - 6):
            for x in range(ox + 6, ox + cell_w - 6):
                idx3 = (y * sheet_w + x) * 3
                sheet[idx3] = 0; sheet[idx3 + 1] = 0; sheet[idx3 + 2] = 0
        bmp = bmps_by_idx[sp["index"]]
        sy = 2 if bmp["height"] <= 48 else 1
        sx = sy * 2 if bmp["width"] * sy * 2 <= cell_w - 16 else sy
        if bmp["height"] * sy > cell_h - 16:
            sy = 1
        dw, dh = bmp["width"] * sx, bmp["height"] * sy
        blit_sprite(sheet, sheet_w, sheet_h, bmp, ox + (cell_w - dw) // 2, oy + (cell_h - dh) // 2,
                    tuple(sp["physical_rgb"]), scale_x=sx, scale_y=sy)
    write_png(ASSETS_DIR / "sprite_sheet.png", sheet_w, sheet_h, sheet)

    # 2. Export levels.json + individual level PNGs + 4x2 all_levels.png
    l_cols, l_rows = 4, 2
    lw, lh, pad = 320, 256, 8
    ov_w = l_cols * lw + (l_cols + 1) * pad
    ov_h = l_rows * lh + (l_rows + 1) * pad
    overview = bytearray(ov_w * ov_h * 3)
    for i in range(0, len(overview), 3):
        overview[i] = 28; overview[i + 1] = 32; overview[i + 2] = 44

    for sc in scenarios:
        w, h, lvl_buf = render_scenario(sc, bmps_by_idx)
        write_png(LEVELS_OUT / f"level_{sc['index'] + 1}.png", w, h, lvl_buf)
        r, c = sc["index"] // l_cols, sc["index"] % l_cols
        ox = pad + c * (lw + pad)
        oy = pad + r * (lh + pad)
        for y in range(lh):
            src_start = y * lw * 3
            dst_start = ((oy + y) * ov_w + ox) * 3
            overview[dst_start : dst_start + lw * 3] = lvl_buf[src_start : src_start + lw * 3]
    write_png(ASSETS_DIR / "all_levels.png", ov_w, ov_h, overview)

    # 3. Export constants.json
    constants = {
        "game_title": "Chuckie Egg",
        "publisher": "A&F Software",
        "original_author": "Nigel Alderton (ZX Spectrum)",
        "bbc_author": "Doug Anderson (BBC Micro)",
        "year": 1983,
        "screen_mode": 2,
        "screen_width_pixels": 160,
        "screen_height_pixels": 256,
        "board_width_cells": 20,
        "board_height_cells": 25,
        "cell_size_pixels": 8,
        "tick_interval_centiseconds": 3,
        "approx_tick_hz": 33.33,
        "initial_lives": 5,
        "max_players": 4,
        "extra_life_interval_points": 10000,
        "harry": {
            "spawn_x": 60,
            "spawn_y": 32,
            "spawn_board_x": 7,
            "spawn_board_y": 2,
            "death_floor_y": 16,
            "states": {"0": "on_wall", "1": "on_ladder", "2": "in_jump", "3": "falling", "4": "on_lift"},
        },
        "lift": {
            "initial_y1": 8,
            "initial_y2": 90,
            "step_y": 2,
            "wrap_top_y": 224,
            "wrap_reset_y": 6,
        },
        "duck": {
            "cage_sprite_x": 0,
            "cage_sprite_y": 220,
            "spawn_x": 4,
            "spawn_y": 204,
            "released_from_round": 1,
        },
        "rounds": [
            {"round": 0, "levels": "1-8",  "duck_loose": False, "chicken_count_rule": "scenario_base", "chicken_speed": 8},
            {"round": 1, "levels": "9-16", "duck_loose": True,  "chicken_count_rule": "zero",          "chicken_speed": 8},
            {"round": 2, "levels": "17-24","duck_loose": True,  "chicken_count_rule": "scenario_base", "chicken_speed": 8},
            {"round": 3, "levels": "25-32","duck_loose": True,  "chicken_count_rule": "always_5",      "chicken_speed": 8},
            {"round": 4, "levels": "33+",  "duck_loose": True,  "chicken_count_rule": "always_5",      "chicken_speed": 5},
        ],
        "scoring": {
            "egg_formula": "min(10, (level_index // 4) + 1) * 100",
            "grain_points": 50,
            "grain_clock_stop_ticks": 20,
            "initial_bonus_formula": "min(9, level_index + 1) * 1000",
            "bonus_tick_points": 10,
        },
        "hitboxes": {
            "chicken_vs_harry": {"dx_max": 5, "dy_min": -13, "dy_max": 15},
            "duck_vs_harry": {"duck_x_offset": 4, "duck_y_offset": -5, "dx_max": 5, "dy_min": -13, "dy_max": 15},
        },
        "default_high_scores": [{"score": 1000, "name": "A&F"} for _ in range(10)],
        "key_press_bits": {"right": 1, "left": 2, "down": 4, "up": 8, "jump": 16, "quit_esc_h": 128},
        "chicken_directions": {"left": 1, "right": 2, "up": 4, "down": 8},
        "chicken_states": {
            "0": "plumb_on_cell_choose_dir",
            "1": "mid_move",
            "2": "going_down_for_grain",
            "4": "consuming_grain",
            "8": "coming_up",
            "16": "finishing",
        },
        "memory_map": {
            "zero_page_state": "&0000-&007F",
            "zero_page_scratch": "&0080-&008F",
            "chicken_arrays": "&0400-&0422",
            "highscore_table": "&0430-&04CF",
            "player_state_blocks": "&0500-&05FF (4 x 64 bytes)",
            "board_array": "&0600-&07F3 (20 x 25 = 500 bytes)",
            "code_relocated": "&0900-&10FF (copied from &3000-&37FF)",
            "code_and_data": "&1100-&2FFF",
            "screen_ram_mode2": "&3000-&7FFF (20 KB)",
        },
    }

    (DATA_DIR / "palette.json").write_text(json.dumps({"mode": 2, "logical_palette": palette}, indent=2) + "\n", encoding="utf-8")
    (DATA_DIR / "sprites.json").write_text(json.dumps({"count": len(sprites_export), "sprites": sprites_export}, indent=2) + "\n", encoding="utf-8")
    (DATA_DIR / "levels.json").write_text(json.dumps({"count": len(scenarios), "scenarios": scenarios}, indent=2) + "\n", encoding="utf-8")
    (DATA_DIR / "constants.json").write_text(json.dumps(constants, indent=2) + "\n", encoding="utf-8")
    (DATA_DIR / "audio.json").write_text(json.dumps(audio, indent=2) + "\n", encoding="utf-8")

    # Manifest with SHA-256 of upstream files
    sources = {}
    for f in sorted(UPSTREAM.iterdir()):
        if f.is_file():
            raw = f.read_bytes()
            sources[f.name] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    manifest = {
        "upstream_repo": "https://github.com/mungre/chuckie",
        "original_source_url": "http://www.bbcmicro.co.uk/game.php?id=25",
        "sources": sources,
        "exported_sprites": len(sprites_export),
        "exported_scenarios": len(scenarios),
    }
    (DATA_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {len(sprites_export)} sprites, {len(scenarios)} levels, palette, constants, audio, and PNG assets.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

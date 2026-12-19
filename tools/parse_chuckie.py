#!/usr/bin/env python3
"""
Pure Python 3 parser for the BBC Micro Chuckie Egg (A&F Software / Doug Anderson,
1983) BeebAsm disassembly files in upstream/ (from mungre/chuckie).

Zero external dependencies.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = ROOT / "upstream"

# Standard BBC Micro physical colour indices (0..7)
BBC_PHYSICAL_RGB: Dict[int, Tuple[str, Tuple[int, int, int]]] = {
    0: ("black",   (0, 0, 0)),
    1: ("red",     (255, 0, 0)),
    2: ("green",   (0, 255, 0)),
    3: ("yellow",  (255, 255, 0)),
    4: ("blue",    (0, 0, 255)),
    5: ("magenta", (255, 0, 255)),
    6: ("cyan",    (0, 255, 255)),
    7: ("white",   (255, 255, 255)),
}

# Verified directly from palette_table in upstream/chuckie.basm (lines 3329-3345).
# Logical colours 0..15 mapped via VDU 19 to physical RGB indices:
#   0 = black (background)
#   1 = yellow (eggs, lifts, title banner)     [left mask &02]
#   2 = magenta (ladders, grain, HUD digits)   [left mask &08]
#   3 = green (brick walls / platforms)        [left mask &0A]
#   4..7  = yellow (Harry & Duck plane, bit 2) [left mask &20]
#   8..11 = cyan (Hen/Chicken plane, bit 3)    [left mask &80]
#  12..15 = yellow (Harry+Chicken overlap)     [left mask &A0]
CHUCKIE_MODE2_LOGICAL_TO_PHYSICAL: Dict[int, int] = {
    0: 0, 1: 3, 2: 5, 3: 2,
    4: 3, 5: 3, 6: 3, 7: 3,
    8: 6, 9: 6, 10: 6, 11: 6,
    12: 3, 13: 3, 14: 3, 15: 3,
}


def parse_number(tok: str) -> int:
    tok = tok.strip()
    if tok.startswith("&"):
        return int(tok[1:], 16)
    if tok.startswith("%"):
        return int(tok[1:], 2)
    return int(tok, 10)


def parse_equb_items(rhs: str) -> List[int]:
    """Parse comma-separated EQUB values including hex (&xx), bin (%xx), dec, and quoted ASCII."""
    out: List[int] = []
    i = 0
    n = len(rhs)
    while i < n:
        while i < n and rhs[i] in " \t,":
            i += 1
        if i >= n or rhs[i] == ";":
            break
        if rhs[i] == '"':
            i += 1
            while i < n and rhs[i] != '"':
                out.append(ord(rhs[i]))
                i += 1
            i += 1
        else:
            start = i
            while i < n and rhs[i] not in ",;":
                i += 1
            tok = rhs[start:i].strip()
            if tok:
                out.append(parse_number(tok) & 0xFF)
    return out


def parse_sprites(path: Path | None = None) -> Tuple[List[dict], Dict[str, dict]]:
    """
    Parse upstream/sprites.basm into:
      - sprite_table: ordered list of {index, width, height, bmp_label}
      - bitmaps: dict of bmp_label -> {width, height, width_bytes, rows, bits}
    """
    text = (path or (UPSTREAM / "sprites.basm")).read_text(encoding="utf-8")
    table: List[dict] = []
    raw_bmps: Dict[str, List[int]] = {}
    cur_label: str | None = None

    for raw_line in text.splitlines():
        line = raw_line.split(";", 1)[0].strip()
        if not line:
            continue
        if line.startswith(".bmp_"):
            cur_label = line[1:].strip()
            raw_bmps[cur_label] = []
            continue
        if line.startswith("SPRITE "):
            parts = [p.strip() for p in line[7:].split(",")]
            table.append({
                "index": len(table),
                "width": parse_number(parts[0]),
                "height": parse_number(parts[1]),
                "bmp": parts[2],
            })
            continue
        if cur_label is not None and (line.startswith("EQUB ") or line.startswith("EQUS ")):
            raw_bmps[cur_label].extend(parse_equb_items(line[5:]))

    bitmaps: Dict[str, dict] = {}
    for entry in table:
        name = entry["bmp"]
        if name.startswith("&"):
            # Entry 0 is the runtime blank screen buffer (&3600)
            continue
        w, h = entry["width"], entry["height"]
        wb = (w + 7) // 8
        data = raw_bmps[name][: wb * h]
        if len(data) != wb * h:
            raise ValueError(f"Sprite {name}: expected {wb * h} bytes, got {len(data)}")
        rows: List[str] = []
        for y in range(h):
            row_bits = "".join(f"{data[y * wb + bx]:08b}" for bx in range(wb))[:w]
            rows.append(row_bits)
        bitmaps[name] = {
            "index": entry["index"],
            "width": w,
            "height": h,
            "width_bytes": wb,
            "rows": rows,
        }
    return table, bitmaps


def parse_scenarios(path: Path | None = None) -> List[dict]:
    """
    Parse all 8 scenarios from upstream/scenes.basm and expand each onto its
    exact 20 x 25 logical board (y=0 bottom .. y=24 top).
    """
    text = (path or (UPSTREAM / "scenes.basm")).read_text(encoding="utf-8")
    scenarios: List[dict] = []
    cur: dict | None = None
    section: str | None = None

    for raw_line in text.splitlines():
        line = raw_line.split(";", 1)[0].strip()
        if not line or line in ("{", "}"):
            continue
        m = re.match(r"^\.scenario_(\d+)$", line)
        if m:
            cur = {
                "index": int(m.group(1)),
                "header": None,
                "walls": [],
                "ladders": [],
                "lift_x_cells": None,
                "eggs": [],
                "grain": [],
                "chickens": [],
            }
            scenarios.append(cur)
            section = "header"
            continue
        if cur is None:
            continue
        if line in (".walls", ".ladders", ".lift", ".eggs", ".grain", ".chickens"):
            section = line[1:]
            continue
        if line.startswith("EQUB "):
            if section == "header":
                parts = [p.strip() for p in line[5:].split(",")]
                cur["header_chicken_count"] = parse_number(parts[-1])
                continue
            vals = parse_equb_items(line[5:])
            if section == "walls":
                cur["walls"].append({"y": vals[0], "x0": vals[1], "x1": vals[2]})
            elif section == "ladders":
                cur["ladders"].append({"x": vals[0], "y0": vals[1], "y1": vals[2]})
            elif section == "lift":
                cur["lift_x_cells"] = vals[0]
            elif section == "eggs":
                cur["eggs"].append({"x": vals[0], "y": vals[1]})
            elif section == "grain":
                cur["grain"].append({"x": vals[0], "y": vals[1]})
            elif section == "chickens":
                cur["chickens"].append({"x": vals[0], "y": vals[1]})

    # Build exact 20x25 board array matching init_and_draw_level (&0600..&07f3)
    for sc in scenarios:
        board = [[0 for _ in range(20)] for _ in range(25)]
        for w in sc["walls"]:
            y = w["y"]
            for x in range(w["x0"], w["x1"] + 1):
                if 0 <= x < 20 and 0 <= y < 25:
                    board[y][x] = 1
        for lad in sc["ladders"]:
            x = lad["x"]
            for y in range(lad["y0"], lad["y1"] + 1):
                if 0 <= x < 20 and 0 <= y < 25:
                    board[y][x] |= 2
        for ei, egg in enumerate(sc["eggs"]):
            x, y = egg["x"], egg["y"]
            if 0 <= x < 20 and 0 <= y < 25:
                board[y][x] = (ei << 4) | 4
        for gi, gr in enumerate(sc["grain"]):
            x, y = gr["x"], gr["y"]
            if 0 <= x < 20 and 0 <= y < 25:
                board[y][x] = (gi << 4) | 8

        sc["chicken_count_base"] = sc.pop("header_chicken_count")
        sc["board"] = board
        assert len(sc["eggs"]) == 12, f"Scenario {sc['index']} has {len(sc['eggs'])} eggs (expected 12)"
    return scenarios


def parse_block_bytes(label: str, path: Path | None = None) -> List[int]:
    """Extract consecutive EQUB/EQUS bytes immediately following `.label` in chuckie.basm."""
    text = (path or (UPSTREAM / "chuckie.basm")).read_text(encoding="utf-8")
    out: List[int] = []
    active = False
    for raw_line in text.splitlines():
        line = raw_line.split(";", 1)[0].strip()
        if not line:
            continue
        if line == f".{label}":
            active = True
            continue
        if active:
            if line.startswith("."):
                break
            if line.startswith("EQUB ") or line.startswith("EQUS "):
                out.extend(parse_equb_items(line[5:]))
            else:
                break
    return out


def parse_palette() -> List[dict]:
    raw = parse_block_bytes("palette_table")
    assert len(raw) == 16, f"Expected 16 palette entries, got {len(raw)}"
    out = []
    for logical, phys in enumerate(raw):
        name, rgb = BBC_PHYSICAL_RGB[phys]
        out.append({
            "logical": logical,
            "physical": phys,
            "name": name,
            "rgb": list(rgb),
        })
    return out


def parse_audio() -> dict:
    def parse_env(label: str) -> dict:
        b = parse_block_bytes(label)
        assert len(b) == 14, f"{label}: expected 14 bytes, got {len(b)}"
        def s8(v: int) -> int:
            return v - 256 if v >= 128 else v
        return {
            "label": label,
            "raw_bytes": b,
            "envelope_number": b[0],
            "step_length_cs": b[1],
            "pitch_deltas": [s8(b[2]), s8(b[3]), s8(b[4])],
            "pitch_steps": [b[5], b[6], b[7]],
            "attack_rate": s8(b[8]),
            "decay_rate": s8(b[9]),
            "sustain_rate": s8(b[10]),
            "release_rate": s8(b[11]),
            "attack_target": b[12],
            "decay_target": b[13],
        }

    dt = parse_block_bytes("dead_tune")
    count = dt[0]
    dead_notes = []
    for i in range(count):
        dead_notes.append({"pitch": dt[1 + i * 2], "duration_cs_x5": dt[2 + i * 2]})

    return {
        "envelopes": [parse_env("envelope1"), parse_env("envelope2"), parse_env("envelope3")],
        "sound_templates": {
            "sound1_motion": {"channel": 0x13, "amplitude_or_env": 1, "duration": 1, "note": "step=0x64, ladder=0x96, jump=0x96+2*vy / 0xBE-2*vy, fall=0x6E-2*vy"},
            "sound2_tune": {"channel": 0x03, "amplitude_or_env": 2, "note": "used by play_tune for dead_tune"},
            "sound3_pickup": {"channel": 0x10, "amplitude_or_env": 3, "duration": 4, "note": "egg pitch=0x06, grain pitch=0x05"},
            "sound4_bonus_tick": {"channel": 0x10, "amplitude_or_env": 1, "pitch": 4, "duration": 1},
        },
        "dead_tune": {
            "note_count": count,
            "notes": dead_notes,
        },
    }


if __name__ == "__main__":
    tbl, bmps = parse_sprites()
    scs = parse_scenarios()
    pal = parse_palette()
    aud = parse_audio()
    print(f"Parsed {len(tbl)} sprite table entries ({len(bmps)} bitmaps), {len(scs)} scenarios, {len(pal)} palette entries, {len(aud['envelopes'])} envelopes.")

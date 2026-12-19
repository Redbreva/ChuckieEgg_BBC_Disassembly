#!/usr/bin/env python3
"""
Produces disassembly/chuckie_annotated.asm by prepending structured subsystem
comment blocks onto upstream/chuckie.basm (from mungre/chuckie) while keeping
100% of every original 6502 instruction, label, and data directive intact.

Verifies exact line-by-line preservation of all non-comment source lines.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = ROOT / "upstream"
OUT = ROOT / "disassembly" / "chuckie_annotated.asm"

HEADER = """; =============================================================================
; Chuckie Egg (BBC Micro Model B, A&F Software / Doug Anderson, 1983)
; Annotated Reference Disassembly
; -----------------------------------------------------------------------------
; Original ZX Spectrum game : Nigel Alderton (1983)
; BBC Micro 6502 conversion : Doug Anderson, A&F Software (1983)
; Upstream BeebAsm source   : https://github.com/mungre/chuckie
;                             (http://www.bbcmicro.co.uk/game.php?id=25)
;
; Screen mode : BBC Micro MODE 2 (160x256, 2 pixels/byte, 20 KB at &3000-&7FFF)
; Colour trick: 4-bitplane XOR palette (palette_table at entry_point) lets
;               Harry/Duck (&20 = plane 2) and Hens (&80 = plane 3) move cleanly
;               over green walls (&0A), magenta ladders/grain (&08), and yellow
;               eggs/lifts (&02) with zero colour clash.
; Timing      : OSWORD 3/4 interval timer >= 3 cs (~33.3 Hz tick loop)
; Note        : upstream/*.basm files remain completely unmodified.
; =============================================================================

"""

SECTION_NOTES = {
    ".select_keys": """
; -----------------------------------------------------------------------------
; SUBSYSTEM: Key Redefinition & Clash Detection (relocated to &0900-&10FF)
; Scans the BBC keyboard matrix via OSBYTE &79/&7A, checking row/column clashes
; so no two chosen keys trigger hardware matrix ghosting.
; -----------------------------------------------------------------------------""",
    ".harry_motion_noises": """
; -----------------------------------------------------------------------------
; SUBSYSTEM: Motion Audio (OSWORD 7, Channel &13, Envelope 1)
; Triggered every even tick while Harry moves:
;   on_wall (0)   -> pitch &64 (footstep)
;   on_ladder (1) -> pitch &96 (rung climb)
;   in_jump (2)   -> ascending &96 + 2*vy, descending &BE - 2*vy
;   falling (3)   -> &6E - 2*vy
;   on_lift (4)   -> pitch &64 if stepping horizontally
; -----------------------------------------------------------------------------""",
    ".draw_sprite": """
; -----------------------------------------------------------------------------
; SUBSYSTEM: MODE 2 1-BPP XOR Sprite Renderer
; All 54 sprites in sprites.basm are 1-bpp monochrome bitmasks. Each set bit
; XORs `sprite_colour_mask_left` (right-shifted by 1 for odd pixel columns)
; directly into MODE 2 screen RAM (&3000-&7FFF).
; -----------------------------------------------------------------------------""",
    ".add_to_score": """
; -----------------------------------------------------------------------------
; SUBSYSTEM: 8-Digit Unpacked Decimal Score & Extra Life
; Each digit (0..9) occupies 1 byte in `current_score` (&28-&2F).
; Carrying/adding into digit index 3 (10,000s place) increments extra_life_flag.
; -----------------------------------------------------------------------------""",
    ".wait_for_interval_timer": """
; -----------------------------------------------------------------------------
; SUBSYSTEM: Frame Pacing (BBC 100 Hz Interval Timer)
; Spins on OSWORD 3 until interval timer >= 3 centiseconds (~33.3 Hz game tick),
; then resets the timer to 0 via OSWORD 4.
; -----------------------------------------------------------------------------""",
    ".init_and_draw_level": """
; -----------------------------------------------------------------------------
; SUBSYSTEM: Scenario Decoder & 20x25 Board Initialisation
; Reads scenario_0..7 from scenes.basm and populates board_page1/2 (&0600-&07F3):
;   bit 0 (1) = wall/platform   (green,   left mask &0A)
;   bit 1 (2) = ladder          (magenta, left mask &08)
;   bit 2 (4) = egg (top nibble = egg index 0..11)     (yellow,  mask &02)
;   bit 3 (8) = grain (top nibble = grain index 0..N)  (magenta, mask &08)
; Draws the duck cage at (0, &DC) and loads up to 5 chicken spawn cells.
; -----------------------------------------------------------------------------""",
    ".update_harry": """
; -----------------------------------------------------------------------------
; SUBSYSTEM: Hen-House Harry Physics State Machine
; harry_state:
;   0 = on_wall     (walk left/right, climb ladder, jump)
;   1 = on_ladder   (climb up/down, dismount or jump off)
;   2 = in_jump     (fixed parabolic arc, bounces horizontally off walls)
;   3 = falling     (accelerates to -3 px/tick; dies if harry_y < &11)
;   4 = on_lift     (rides one of the two alternating vertical lifts)
; Egg pickup   : min(10, (level_number >> 2) + 1) * 100 pts (sound3 pitch &06)
; Grain pickup : 50 pts + freezes bonus timer for 20 ticks (sound3 pitch &05)
; -----------------------------------------------------------------------------""",
    ".update_lift": """
; -----------------------------------------------------------------------------
; SUBSYSTEM: Alternating Vertical Lifts (Scenarios 2-6 / Levels 3-7)
; Two platforms at lift_x move alternately +2 px per tick starting at
; lift_y1=&08 (8) and lift_y2=&5A (90), wrapping from &E0 (224) back to &06 (6).
; -----------------------------------------------------------------------------""",
    ".update_birds_timers": """
; -----------------------------------------------------------------------------
; SUBSYSTEM: Hen (Ostrich) & Mother Duck AI + Bonus Timer Countdown
; Hen states (mutually exclusive):
;   0 = plumb on cell, choose next direction (left/right/up/down)
;   1 = mid-move between cells
;   2 = going down for grain
;   4 = consuming grain
;   8 = coming back up
;  16 = finishing eating cycle
; Duck is caged during Round 0 (levels 1-8) and released on Round 1+ (level 9+).
; -----------------------------------------------------------------------------""",
    ".hit_test_birds": """
; -----------------------------------------------------------------------------
; SUBSYSTEM: Bird Collision Detection
; Chicken vs Harry: |cx - hx| <= 5  AND  (cy - 1 - hy + 14) < 29
; Duck vs Harry   : |dx + 4 - hx| <= 5  AND  (dy - 5 - hy + 14) < 29
; Sets `dead_flag` on overlap.
; -----------------------------------------------------------------------------""",
    ".init_highscores": """
; -----------------------------------------------------------------------------
; SUBSYSTEM: High Score Table (&0430-&04CF)
; 10 entries of 16 bytes each (8 score digits + ASCII name), seeded with
; score = 1,000 and name = "A&F" (&41, &26, &46).
; -----------------------------------------------------------------------------""",
    ".entry_point": """
; -----------------------------------------------------------------------------
; SUBSYSTEM: Entry Point, Main Game Loop & Round Progression
; Relocates &3000-&37FF -> &0900-&10FF, sets MODE 2 + custom 16-entry palette,
; defines SOUND envelopes 1-3, initializes high scores, and enters carousel.
; Round progression:
;   Round 0 (L1-8)  : duck caged, scenario chicken count, speed 8
;   Round 1 (L9-16) : duck LOOSE, 0 chickens, speed 8
;   Round 2 (L17-24): duck LOOSE, scenario chicken count, speed 8
;   Round 3 (L25-32): duck LOOSE, 5 chickens, speed 8
;   Round 4+ (L33+) : duck LOOSE, 5 chickens, speed 5 (faster)
; -----------------------------------------------------------------------------""",
}


def main() -> int:
    src = (UPSTREAM / "chuckie.basm").read_text(encoding="utf-8")
    out_lines = [HEADER.rstrip("\n")]
    injected = 0

    for line in src.splitlines():
        stripped = line.strip()
        if stripped in SECTION_NOTES:
            out_lines.append(SECTION_NOTES[stripped].lstrip("\n"))
            injected += 1
        out_lines.append(line)

    out_text = "\n".join(out_lines) + "\n"
    OUT.write_text(out_text, encoding="utf-8")

    # Verify 100% of original lines are intact (ignoring added `;` comment lines)
    def sig_lines(txt: str) -> list[str]:
        return [l for l in txt.splitlines() if l.strip() and not l.lstrip().startswith(";")]

    orig_sig = sig_lines(src)
    new_sig = sig_lines(out_text)
    assert orig_sig == new_sig, f"Mismatch! orig={len(orig_sig)} new={len(new_sig)}"
    print(f"Wrote {OUT} ({injected}/{len(SECTION_NOTES)} blocks, {len(orig_sig)}/{len(new_sig)} source lines intact)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

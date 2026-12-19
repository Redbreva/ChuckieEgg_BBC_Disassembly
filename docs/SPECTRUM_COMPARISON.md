# BBC Micro vs. ZX Spectrum *Chuckie Egg* Comparison

Both versions share **Nigel Alderton**'s 1983 design, the same **8 core scenarios** (`12` eggs each), alternating vertical lifts, grain-eating hens, and the caged mother duck released on Level 9.

| Aspect | BBC Micro (Doug Anderson, A&F 1983) | ZX Spectrum (Nigel Alderton, A&F 1983) |
|---|---|---|
| CPU / Display | 6502 @ 2 MHz, **MODE 2** (`160×256` 2-bpp double-wide) | Z80 @ 3.5 MHz, `256×192` + 8×8 colour attributes |
| Colour handling | **4-bitplane XOR palette trick** — zero attribute clash | Classic Spectrum attribute clash where sprites overlap |
| Palette | Green walls, Magenta ladders/grain, Yellow Harry/eggs/duck/lifts, Cyan hens | Purple/pink ladders, green/yellow platforms, yellow Harry, magenta/white birds |
| Audio | **TI SN76489** 3-channel PSG + `OSWORD 8` envelopes | 1-bit beeper |
| High score table | **10 entries**, seeded with `"A&F"` / `1,000` | High score table seeded differently |
| Default keys | Customizable with matrix clash detection (`K` on carousel) | Fixed or redefinable depending on release |
| Egg scoring | `min(10, (level >> 2) + 1) × 100` (steps up every **4** levels) | Matches A&F design (`100`–`1,000` cap) |
| Speed & feel | Smooth **~33.3 Hz** timer-locked loop (`OSWORD 3/4`, 3 cs) | Frame-paced to Z80 loop speed |

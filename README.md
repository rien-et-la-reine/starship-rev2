# Starship rev.2

Split 36 key wireless keyboard: nice!nano, Choc v2 hotswap, two main boards and two thumb boards joined by TRRS cables.

## Status: not built yet

No rev.2 board has been made or tested. The boards pass KiCad's checks, and the keys sit where they do on rev.1, which works. The wiring, the stabilizer fit and the keycaps haven't been tried on real parts. If you order these boards before this note is gone, you're testing them.

There's no rev.2 firmware yet. Rev.1 firmware won't work, because the pins are different. The new pins are in `pinmap.md`.

## Ordering the boards

Each zip in `gerbers` is a separate board. All are 2 layers.

| File | Quantity per keyboard | Size | Thickness |
|---|---|---|---|
| `starship_rev2_left_main.zip` | 1 | 122.2 x 94.2 mm | 1.6 mm |
| `starship_rev2_right_main.zip` | 1 | 122.2 x 94.2 mm | 1.6 mm |
| `starship_rev2_left_thumb.zip` | 1 | 48.1 x 43.7 mm | 1.6 mm |
| `starship_rev2_right_thumb.zip` | 1 | 48.1 x 43.7 mm | 1.6 mm |
| `starship_rev2_thumb_plate.zip` | 2 | 47.4 x 26.0 mm | **1.2 mm** |

- The plate has to be 1.2 mm, or the stabilizer's clips won't fit. Most board makers default to 1.6 mm.
- The plate has no silkscreen on purpose.
- The plate is only needed for a stabilizer on the 2u thumb keys. It sits on 1 mm spacers, held by M2 screws.
- The bare metal in the logos takes the color of the board finish: gold with ENIG, silver with HASL.

## Before you connect a battery

**Check that the red wire lines up with the `+` on the board.** Battery plugs aren't wired to a standard, and a reversed battery can destroy the controller. If it's the wrong way round, swap the two wires in the plug. The connector is a 2 pin JST PH, and the space under the controller is sized for a 301230 cell (3 x 12 x 30 mm). Buy a cell with built-in protection.

## About the files

Open `starship.kicad_pro` in KiCad 10. All four boards share `starship.kicad_pcb`, and each board has its own schematic sheet and its own ground: `GND_LM`, `GND_LT`, `GND_RM` and `GND_RT`. These are KiCad's stock `GND` symbols with the Value changed, so if you copy one to another sheet, change its Value to match.

- The nice!nanos go on the front, component side facing the board, USB toward the outer edge. Rev.1 had them component side up.
- The thumb switches are spaced for a 1.5u key beside a 2u key. A 1.25u and 1.75u pair also lines up flush. The 2u key has cutouts for a plate mounted Kailh CPG1353G24D01 stabilizer, and its switch is turned a quarter turn so the socket clears them.
- Thumb board screws: `H303`-`H306` (left) and `H501`, `H504`-`H506` (right) are for the rev.3 bracket and the 2u key's stabilizer plate. The other two on each board match rev.1.
- `thumb_plate/thumb_plate.kicad_pcb` is the 2u key's stabilizer plate: a separate 1.2 mm board on 1 mm spacers. One design fits both halves, turned over on the right. The screw holes only line up the correct way up.
- `keycaps` has blank caps to sculpt from, flat and with a 12 degree tilt. The tilted ones go on the top and bottom rows, high side away from the home row. The `Homing` caps are flat 1u caps with a raised mark for the index fingers: the star goes on the left, the tilde on the right, and the plain bar is there if you'd rather have that on both. The board's 3D view uses this set, shown see-through. `Tilt_test_8_12_15.stl` is a print of seven caps for comparing tilts: one dot on the high side is 8 degrees, two is 12, three is 15, and the flat one has none. Drawn from scratch, CC0 (full text in `starship.3dshapes/LICENSE.txt`).
- Main board screws: `H207`, `H208`, `H407` and `H408` are for the rev.3 bracket. The rest match rev.1.
- `pinmap.md` has the GPIO and ZMK pin tables.

## License

- **Hardware:** Copyright 2026 Harsh Patel. This source describes Open Hardware and is licensed under the CERN-OHL-P v2. You may redistribute and modify it and make products using it under the terms of the [CERN-OHL-P v2](LICENSE) (https://cern.ch/cern-ohl). It is distributed WITHOUT ANY EXPRESS OR IMPLIED WARRANTY, INCLUDING OF MERCHANTABILITY, SATISFACTORY QUALITY AND FITNESS FOR A PARTICULAR PURPOSE. Please see the CERN-OHL-P v2 for applicable conditions.
- **Firmware:** [MIT](firmware/LICENSE). It covers anything in the `firmware` folder, which is empty for now.
- **3D models and keycaps:** the files in `starship.3dshapes` and `keycaps` are [CC0](starship.3dshapes/LICENSE.txt). Both were made with AI and very minimal human involvement, so use them at your own risk. See the notices for the [models](starship.3dshapes/README.md) and the [keycaps](keycaps/README.md).
- **Other people's work:** the parts in the table below keep their own licenses. "Project's own" means the hardware license above.

## Where the parts come from

| Part | Source | License |
|---|---|---|
| All symbols except `nice_nano`; battery, power switch, reset and mounting hole footprints | [KiCad libraries](https://gitlab.com/kicad/libraries). Unchanged, except that the two placed battery connectors have edited silkscreen | [CC BY-SA 4.0 with KiCad's exception](https://www.kicad.org/libraries/license/) |
| `TRRS-PJ-320A` footprint | [Keebio-Parts.pretty](https://github.com/keebio/Keebio-Parts.pretty), pads renamed to T, R1, R2 and S, courtyard added, 3D model replaced with this project's own | MIT, (c) 2018 Keebio |
| `Tenting_Puck` footprint | [splitkb/tenting_puck](https://github.com/splitkb/tenting_puck) | [MIT](https://github.com/splitkb/tenting_puck/blob/HEAD/LICENSE), (c) 2023 splitkb.com |
| `Choc_v2_Hotswap_*` footprints | drawn for this project from Kailh drawing KHA-PG1353 (CPG135301D03) and [socket specification KH-PS-1702-35](https://cdn.shopify.com/s/files/1/0588/1108/9090/files/5118-Choc-Socket.pdf). The 2u version's stabilizer cutouts use sizes from [Keebio-Parts.pretty](https://github.com/keebio/Keebio-Parts.pretty) | project's own, cutouts MIT, (c) 2018 Keebio |
| `nice_nano` symbol and footprint | drawn for this project from the [nice!nano pinout](https://nicekeyboards.com/docs/nice-nano/pinout-schematic) | project's own |
| `Logo_rien_la_reine` and `Wordmark_STAR_SHIP` footprints | traced from the logo in the schematic title blocks; the wordmark letters are outlines from [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) Bold | project's own; the font is SIL OFL 1.1, which allows this use |
| Openings in `thumb_plate` | sizes from [kb-plategen](https://github.com/keebio/kb-plategen) | MIT, (c) 2026 Keebio |
| 3D models in `starship.3dshapes` | drawn for this project, without copying anyone else's models. Sizes and shapes come from drawings and data sheets, some with their own terms, listed in the license file: XKB PJ-320A, Kailh KHA-PG1353 and KH-PS-1702-35, Alps SSSS811101, the [nice!nano docs](https://nicekeyboards.com/docs/nice-nano/pinout-schematic), and the socket height from [Mechboards](https://mechboards.co.uk/products/machine-pin-sockets). The battery plug was sized to fit KiCad's JST connector model, which isn't included in it. Also the Keebio footprint above | [CC0 1.0](starship.3dshapes/LICENSE.txt) |
| Front artwork | Nasmyth & Carpenter, *The Moon*, 1874 | public domain |

The MIT license text for the Keebio and splitkb parts is in `starship.pretty/LICENSE-third-party.txt`, and the plate's is in `thumb_plate/LICENSE-third-party.txt`.

In the 3D view the controllers sit 4.7 mm above the board on machine-pin sockets. That height is a shop's approximate figure and the small parts on the nice!nano are placed by eye, so measure real parts before finalising a case. The stabilizer model is an estimate made from photos; its license note lists the likely error.

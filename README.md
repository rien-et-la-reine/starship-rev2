# Starship rev.2

Split 36 key wireless keyboard: nice!nano, Choc v2 hotswap, two main boards and two thumb boards joined by TRRS cables, like rev.1.

## Status: not built yet

No rev.2 board has been made or tested, and neither have the stabilizer fit, the keycaps or the printed base. If you order these boards before this note is gone, you're testing them.

The ZMK firmware is in its own repo, [zmk-starship-rev2](https://github.com/rien-et-la-reine/zmk-starship-rev2), also untested. Rev.1 firmware won't work, because this revision moved from matrix to direct scan.

## Ordering the boards

Each zip in `gerbers` is a separate board. All are 2 layers. The thumb boards sit at an angle in their files, so an order page may show them as about 60 x 60 mm.

| File | Quantity per keyboard | Size | Thickness |
|---|---|---|---|
| `starship_rev2_left_main.zip` | 1 | 122.2 x 94.2 mm | 1.6 mm |
| `starship_rev2_right_main.zip` | 1 | 122.2 x 94.2 mm | 1.6 mm |
| `starship_rev2_left_thumb.zip` | 1 | 48.1 x 42.2 mm | 1.6 mm |
| `starship_rev2_right_thumb.zip` | 1 | 48.1 x 42.2 mm | 1.6 mm |
| `starship_rev2_thumb_plate.zip` | 2 | 47.4 x 26.0 mm | **1.2 mm** |

- Order the four keyboard boards in black with white silkscreen. On a light board with dark ink, the front artwork would show as a negative.
- Order the plate at 1.2 mm, since most board makers default to 1.6 mm. That thickness isn't from Kailh, so check that your stabilizer clips in.
- The plate is only needed for a stabilizer on the 2u thumb keys. It sits on 1 mm spacers, held by M2 screws.

## Electronics

For one keyboard, both halves:

| Part | Quantity | Reference | Notes |
|---|---|---|---|
| nice!nano v2 | 2 | `U201`, `U401` | |
| 12 pin machine-pin socket strip, with matching pins | 4 | under each nice!nano | two per controller. They lift it about 4.7 mm off the board, which leaves about 3.1 mm for the battery |
| Kailh Choc v2 switch | 36 | `S2xx`-`S5xx` | such as the White Rain. Choc v1 won't fit |
| Kailh Choc hotswap socket, CPG135001S30 | 36 | `S2xx`-`S5xx` | soldered to the back |
| TRRS jack, PJ-320A | 4 | `J202`, `J301`, `J402`, `J501` | |
| Slide switch, MSK12C02 | 2 | `SW201`, `SW401` | power, soldered to the back |
| Side push button, Panasonic EVQPUC | 2 | `SW202`, `SW402` | reset, soldered to the back |
| JST PH 2 pin connector, S2B-PH-K | 2 | `J201`, `J401` | battery |
| 301230 lithium cell, 3 x 12 x 30 mm, with a JST PH plug | 2 | | with built-in protection, and no thicker than 3 mm. Check the wires first, as described below |
| Kailh Choc v2 2u stabilizer, CPG1353G24D01 | 2 | | optional, for the 2u thumb keys. Needs the stabilizer plate |

There are no diodes or resistors, because every key has its own pin. The two TRRS cables, screws and spacers are in the [base README](base/README.md#hardware-for-both-halves), and the keycaps are in the [keycaps README](keycaps/README.md).

## Before you connect a battery

**Check that the red wire lines up with the `+` on the board.** Battery plugs aren't wired to a standard, and a reversed battery can destroy the controller. If it's the wrong way round, swap the two wires in the plug.

## About the files

All four boards share `starship.kicad_pcb`, and each board has its own schematic sheet and its own ground: `GND_LM`, `GND_LT`, `GND_RM` and `GND_RT`.

- The nice!nanos go on the front, component side facing the board, USB toward the outer edge. Rev.1 had them component side up.
- The thumb switches are spaced for a 1.5u key beside a 2u key. A 1.25u and 1.75u pair also fits.
- Thumb board screws: `H303`-`H306` (left) and `H501`, `H504`-`H506` (right) hold it to the rev.2 base and carry the 2u key's stabilizer plate. The other two on each board match rev.1.
- `thumb_plate` is the 2u key's stabilizer plate. One design fits both halves, turned over on the right.
- `keycaps` has 13 printable caps and the script that draws them. The [keycaps README](keycaps/README.md) says which to print and where each one goes.
- Main board screws: the four small holes of the tenting puck (`H206` left, `H406` right) hold it to the rev.2 base, with or without a puck. `H201`-`H204` and `H402`-`H405` match rev.1.
- `base` has the printed base, with a folding thumb. The [base README](base/README.md) lists what to print and buy.
- `pinmap.md` has the GPIO and ZMK pin tables.

## License

- **Hardware:** Copyright 2026 Harsh Patel. This source describes Open Hardware and is licensed under the CERN-OHL-P v2. You may redistribute and modify it and make products using it under the terms of the [CERN-OHL-P v2](LICENSE) (https://cern.ch/cern-ohl). It is distributed WITHOUT ANY EXPRESS OR IMPLIED WARRANTY, INCLUDING OF MERCHANTABILITY, SATISFACTORY QUALITY AND FITNESS FOR A PARTICULAR PURPOSE. Please see the CERN-OHL-P v2 for applicable conditions.
- **Firmware:** in its own repo, [zmk-starship-rev2](https://github.com/rien-et-la-reine/zmk-starship-rev2), under the MIT license.
- **3D models and keycaps:** the files in `starship.3dshapes` and `keycaps` are [CC0](starship.3dshapes/LICENSE.txt). Both were made almost entirely with AI and very minimal human involvement, so use them at your own risk. See the notices for the [models](starship.3dshapes/README.md) and the [keycaps](keycaps/README.md).
- **Base:** everything in `base` is [CC BY-SA 4.0](base/LICENSE.txt).
- **Other people's work:** the parts in the table below keep their own licenses. "Project's own" means the hardware license above.

## Where the parts come from

| Part | Source | License |
|---|---|---|
| All symbols except `nice_nano`; battery, power switch, reset and mounting hole footprints | [KiCad libraries](https://gitlab.com/kicad/libraries). Unchanged, except that the two placed battery connectors have edited silkscreen | [CC BY-SA 4.0 with KiCad's exception](https://www.kicad.org/libraries/license/) |
| `TRRS-PJ-320A` footprint | [Keebio-Parts.pretty](https://github.com/keebio/Keebio-Parts.pretty), pads renamed to T, R1, R2 and S, courtyard added, 3D model replaced with this project's own | MIT, (c) 2018 Keebio |
| `Tenting_Puck` footprint | [splitkb/tenting_puck](https://github.com/splitkb/tenting_puck) | [MIT](https://github.com/splitkb/tenting_puck/blob/HEAD/LICENSE), (c) 2023 splitkb.com |
| `Choc_v2_Hotswap_*` footprints | drawn for this project from [Kailh drawing KHA-PG1353 (CPG135301D03)](https://www.kailhswitch.com/Content/upload/pdf/202015927/PG135301D03.pdf) and [socket specification KH-PS-1702-35](https://cdn.shopify.com/s/files/1/0588/1108/9090/files/5118-Choc-Socket.pdf). The 2u version's stabilizer cutouts use sizes from [Keebio-Parts.pretty](https://github.com/keebio/Keebio-Parts.pretty) | project's own, cutouts MIT, (c) 2018 Keebio |
| `nice_nano` symbol and footprint | drawn for this project from the [nice!nano pinout](https://nicekeyboards.com/docs/nice-nano/pinout-schematic) | project's own |
| `Logo_rien_la_reine`, `Logo_star_tilde` and `Wordmark_STAR_SHIP` footprints | traced from the logo in the schematic title blocks; the wordmark letters are outlines from [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) Bold | project's own; the font is SIL OFL 1.1, which allows this use |
| Openings in `thumb_plate` | sizes from [kb-plategen](https://github.com/keebio/kb-plategen) | MIT, (c) 2026 Keebio |
| 3D models in `starship.3dshapes` | drawn for this project, without copying anyone else's models. Sizes and shapes come from drawings and data sheets, some with their own terms, listed in the license file: XKB PJ-320A, Kailh KHA-PG1353 and KH-PS-1702-35, Alps SSSS811101, the [nice!nano docs](https://nicekeyboards.com/docs/nice-nano/pinout-schematic), and the socket height from [Mechboards](https://mechboards.co.uk/products/machine-pin-sockets). | [CC0 1.0](starship.3dshapes/LICENSE.txt) |
| Front artwork | two plates from Nasmyth & Carpenter, *The Moon*, 1874: a group of lunar mountains (left) and *Normal Lunar Crater* (right), redrawn as printable dots. The images are in `art` | public domain |

The MIT license text for the Keebio and splitkb parts is in `starship.pretty/LICENSE-third-party.txt`, and the plate's is in `thumb_plate/LICENSE-third-party.txt`.

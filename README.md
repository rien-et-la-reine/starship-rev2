# Starship rev.2

Split 36 key wireless keyboard: nice!nano, Choc v2 hotswap, two main boards and two thumb boards joined by TRRS cables, like rev.1.

![Render of both halves in the typing position, with black keycaps, a black base and pink TRRS jacks](images/keyboard.jpg)

*All the pictures here are renders, and the TRRS cables aren't shown.*

## Status: not built yet

No rev.2 board has been made or tested, and neither have the stabilizer fit, the keycaps or the printed base. If you order these boards before this note is gone, you're testing them.

The ZMK firmware is in its own repo, [zmk-starship-rev2](https://github.com/rien-et-la-reine/zmk-starship-rev2), also untested. Rev.1 firmware won't work, because this revision moved from matrix to direct scan.

## Ordering the boards

![Render of all four boards on the base from above, without switches, showing the lunar mountains on the left half and the crater on the right](images/boards.jpg)

Each zip in `gerbers` is a separate board. All are 2 layers. The thumb boards sit at an angle in their files, so an order page may show them as about 60 x 60 mm.

| File | Quantity per keyboard | Size | Thickness |
|---|---|---|---|
| `starship_rev2_left_main.zip` | 1 | 122.2 x 94.2 mm | 1.6 mm |
| `starship_rev2_right_main.zip` | 1 | 122.2 x 94.2 mm | 1.6 mm |
| `starship_rev2_left_thumb.zip` | 1 | 48.1 x 42.2 mm | 1.6 mm |
| `starship_rev2_right_thumb.zip` | 1 | 48.1 x 42.2 mm | 1.6 mm |
| `starship_rev2_thumb_plate.zip` | 2 | 47.4 x 26.0 mm | **1.2 mm** |

- Order the four PCBs in black with white silkscreen. On a light board with dark ink, the front artwork would show as a negative.
- Order the plate at 1.2 mm, since most board makers default to 1.6 mm. 1.2 mm is a best guess—verify stabilizer clip fit.
- The plate is only needed for a stabilizer on the 2u thumb keys. It sits on 1 mm spacers, held by M2 screws.

## Electronics

For one keyboard, both halves:

| Part | Quantity | Reference | Notes |
|---|---|---|---|
| nice!nano v2 | 2 | `U201`, `U401` | |
| 12 pin machine-pin socket strip, with matching pins | 4 | under each nice!nano | lifts it ~4.7 mm off the board, leaving ~3.1 mm for the battery |
| Kailh Choc v2 switch | 36 | `S2xx`-`S5xx` | such as the White Rain. Choc v1 won't fit |
| Kailh Choc hotswap socket, CPG135001S30 | 36 | `S2xx`-`S5xx` | soldered to the back |
| TRRS jack, PJ-320A | 4 | `J202`, `J301`, `J402`, `J501` | |
| Slide switch, MSK12C02 | 2 | `SW201`, `SW401` | power, soldered to the back |
| Side push button, Panasonic EVQPUC | 2 | `SW202`, `SW402` | reset, soldered to the back |
| JST PH 2 pin connector, S2B-PH-K | 2 | `J201`, `J401` | battery |
| 301230 LiPo with protection circuit and JST PH plug | 2 | | ≤ 3 mm thick. Check polarity first (see below) |
| Kailh Choc v2 2u stabilizer, CPG1353G24D01 | 2 | | optional, for the 2u thumb keys. Needs the stabilizer plate |

No diodes (direct pin). The two TRRS cables, screws and spacers are in the [base README](base/README.md#hardware-for-both-halves), and the keycaps are in the [keycaps README](keycaps/README.md).

## Before you connect a battery

**Check that the red wire lines up with the `+` on the board.** Battery plugs aren't wired to a standard, if it's the wrong way around swap the two wires in the plug. A reversed battery can damage the controller.

## About the files

All four boards share `starship.kicad_pcb`, with a separate schematic sheet per board.

- The nice!nanos go on the front, component side facing the board, USB toward the outer edge. Rev.1 had them component side up.
- The thumb switches are spaced for a 1.5u key beside a 2u key. A 1.25u and 1.75u pair also fits.
- The rev.1 mounting holes are still there; the rev.2 base uses the tenting puck holes on the main boards (with or without a puck) and four holes on each thumb board (which also hold the 2u stabilizer plate).
- `thumb_plate` is the 2u stabilizer plate. One design fits both halves, flipped over on the right.
- `base` has the printed base with a folding thumb. See the [base README](base/README.md).
- `keycaps` has 13 printable caps and the script that generates them. See the [keycaps README](keycaps/README.md).
- `pinmap.md` has the GPIO and ZMK pin tables.
- `case` has a folded aluminum travel case, also not made or tested yet. See the [case README](case/README.md).

## License

- **Hardware:** Copyright 2026 Harsh Patel. This source describes Open Hardware and is licensed under the CERN-OHL-P v2. You may redistribute and modify it and make products using it under the terms of the [CERN-OHL-P v2](LICENSE) (https://cern.ch/cern-ohl). It is distributed WITHOUT ANY EXPRESS OR IMPLIED WARRANTY, INCLUDING OF MERCHANTABILITY, SATISFACTORY QUALITY AND FITNESS FOR A PARTICULAR PURPOSE. Please see the CERN-OHL-P v2 for applicable conditions.
- **Firmware:** in its own repo, [zmk-starship-rev2](https://github.com/rien-et-la-reine/zmk-starship-rev2), under the MIT license.
- **3D models and keycaps:** `starship.3dshapes` and `keycaps` are [CC0](starship.3dshapes/LICENSE.txt). Both were made almost entirely with AI and very minimal human involvement, so use them at your own risk. See the notices for the [models](starship.3dshapes/README.md) and the [keycaps](keycaps/README.md).
- **Base and travel case:** everything in `base` and `case` is [CC BY-SA 4.0](base/LICENSE.txt).
- **Third-party parts:** the parts below keep their own licenses.

## Where the parts come from

| Part | Source | License |
|---|---|---|
| Standard symbols and footprints | [KiCad libraries](https://gitlab.com/kicad/libraries) | [CC BY-SA 4.0 with KiCad's exception](https://www.kicad.org/libraries/license/) |
| `TRRS-PJ-320A` footprint | [Keebio-Parts.pretty](https://github.com/keebio/Keebio-Parts.pretty) (modified) | MIT, (c) 2018 Keebio |
| `Tenting_Puck` footprint | [splitkb/tenting_puck](https://github.com/splitkb/tenting_puck) | [MIT](https://github.com/splitkb/tenting_puck/blob/HEAD/LICENSE), (c) 2023 splitkb.com |
| `Choc_v2_Hotswap_*` footprints | Drawn from [Kailh KHA-PG1353](https://www.kailhswitch.com/Content/upload/pdf/202015927/PG135301D03.pdf) and [KH-PS-1702-35](https://cdn.shopify.com/s/files/1/0588/1108/9090/files/5118-Choc-Socket.pdf); 2u stabilizer cutouts from [Keebio-Parts.pretty](https://github.com/keebio/Keebio-Parts.pretty) | CERN-OHL-P v2; cutouts MIT, (c) 2018 Keebio |
| `nice_nano` symbol and footprint | Drawn from the [nice!nano pinout](https://nicekeyboards.com/docs/nice-nano/pinout-schematic) | CERN-OHL-P v2 |
| `Logo_rien_la_reine`, `Logo_star_tilde`, `Wordmark_STAR_SHIP` | Custom logos; wordmark outlined from [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) Bold | CERN-OHL-P v2; font SIL OFL 1.1 |
| Board text | JetBrains Mono ExtraBold, embedded in `starship.kicad_pcb` so the text looks right without installing it | SIL OFL 1.1 |
| Openings in `thumb_plate` | [kb-plategen](https://github.com/keebio/kb-plategen) | MIT, (c) 2026 Keebio |
| 3D models in `starship.3dshapes` | Drawn from manufacturer datasheets, product photos, pinout diagrams | [CC0 1.0](starship.3dshapes/LICENSE.txt) |
| Front artwork | Two plates from Nasmyth & Carpenter, *The Moon* (1874), halftoned for silkscreen (`art/`) | Public domain |

Third-party MIT license texts are in `starship.pretty/LICENSE-third-party.txt` and `thumb_plate/LICENSE-third-party.txt`.
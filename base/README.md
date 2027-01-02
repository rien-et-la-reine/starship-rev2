# Rev.2 base

A printed base for Starship rev.2: a flat tray under each main board, and a hinged tray for the thumb.

![Render of the left half in the typing position, with the thumb folded down](../images/thumb.jpg)

*All the pictures here are renders, in black nylon.*

**Nothing here has been printed or tried yet, so use it at your own risk.** The parts have only been checked against 3D models, and some of those are estimates. Print and test one half before you print both.

It was made with heavy use of Claude Opus 5.6 working from my original Rev.1 base with extensive manual review as well as some simulation testing, but hasn't been physically validated yet (and likely will not be for a little while).

The thumb locks in three positions with one knob:

| Position | Thumb fold | Tent | Leg |
|---|---|---|---|
| Typing | 57° | 15.6° | `Leg` |
| Flat on the desk | 0° | 0° | `Flat_foot` |
| Stowed | 180°, under the main tray | n/a | either one |

![Renders of the left half typing, flat on the desk and stowed with the flat foot](../images/positions.jpg)

![Render of the stowed left half from below, with the thumb folded against the main tray](../images/stowed.jpg)

## What to print

The STEP files in this folder:

| File | Quantity |
|---|---|
| `Main_tray_left`, `Main_tray_right` | 1 each |
| `Thumb_tray_left`, `Thumb_tray_right` | 1 each |
| `Leg` | 2 |
| `Flat_foot` | 2 |
| `Hinge_knob` | 2 |

It's designed for MJF nylon (PA12) from a printing service, and other printers and materials haven't been considered. The thinnest walls are 1.2 mm, so you may get a thin wall warning.

## Hardware for both halves

| Part | Quantity | Where |
|---|---|---|
| M4 x 50 hex-head bolt, full thread (DIN 933) | 2 | hinge, head sits in the printed knob |
| M4 nut (DIN 934) | 2 | hinge, in the end of the barrel |
| M3 x 20 socket-head bolt (DIN 912) | 2 | legs |
| M3 x 8 hex-head bolt (DIN 933) | 2 | flat feet |
| M3 nut (DIN 934) | 4 | 1 in each main tray, 1 in each leg |
| M2 x 8 socket-head screw (DIN 912) | 8 | thumb boards, with the stabilizer plate (M2 x 6 without it) |
| M2 x 12 socket-head screw (DIN 912) | 8 | main boards, without a puck |
| M2 nut (DIN 934) | 16 | 8 thumb, 8 main (main ones only without a puck) |
| M2 washer, 5 x 0.3 mm (DIN 125) | 16 | 8 under the main spacers, 8 under the main nuts when no puck |
| M2 spacer, 4 mm long, 4 to 5 mm wide, no thread | 8 | main boards |
| M2 spacer, 1 mm long | 8 | thumb boards, under the stabilizer plate |
| Stick-on rubber dome, 11.2 x 5.1 mm (such as 3M SJ5003) | 12 | 4 fixed feet, 1 leg and 1 flat foot per half |
| TRRS cable, 4-pole, right-angle at the thumb end | 2 | plug sticking out ≤ 12 mm, width ≤ 9 mm |

The M2 screw heads can't be wider than 3.8 mm or taller than 2 mm, because they sit right beside the switches. Knurled heads can run close to 4 mm, so measure yours.

All 12 domes need to be the same height, at least 4.6 mm tall and no wider than about 11.4 mm. 3M allows its domes to be 0.5 mm over or under size, so measure yours before you order the prints. If they're wider, raise `CUP_ROOM` (see [Changing it](#changing-it)).

**With splitkb tenting pucks:** use M2 x 8 on the main boards instead of M2 x 12, and leave out the 8 nuts and 8 washers under the main trays. The 4 mm screws that come with the puck are too short here.

![Render of the left half from below, with a black puck fitted in the main tray](../images/underside.jpg)

**Tools:** 1.5 mm and 2.5 mm hex keys (the 2.5 mm one with at least 18 mm of reach), a 4 mm spanner or nut driver, tweezers, superglue, isopropyl alcohol and calipers.

## Putting it together

- Glue the M3 nut into each main tray before mounting the board—nothing else retains it when the leg is off.
- Main board, from the top: M2 x 12 screw, board, 4 mm spacer, washer, tray, washer, nut.
- Thumb board, from the top: M2 x 8 screw, stabilizer plate, 1 mm spacer, board, tray. The nuts slide into the tray's posts from the side.
- Hinge: glue the bolt's head into the knob, and put the M4 nut in the open end of the main tray's barrel. The bolt goes in from the front.
- Fit the bolts in the legs and flat feet before sticking their domes on, since the dome covers the bolt.
- Wipe the cups with IPA first, then press the domes in firmly. On the trays, push each dome against the side of its cup nearest the hinge—the desk pushes it that way when tented, so the cup takes the load instead of just the adhesive.
- To fold the thumb, loosen the knob, slide the thumb about 1.6 mm towards you along the hinge, turn it, then slide it back and tighten. The cable can stay plugged in if it has enough slack.
- Don't carry the keyboard or lean on it by the thumb. The hinge teeth are the weakest part; rough simulation puts failure around 2–3 kg of downward force on the outer thumb key.

## Another typing angle

The hinge teeth are on the main tray, so another angle only needs a new thumb tray and leg. The fold can be 34° to 57°, and the tent follows it: 34° gives 9.9°, 41° gives 11.8° and 50° gives 14.0°. The script needs Python 3.9+, [KiCad](https://www.kicad.org) 10 and [FreeCAD](https://www.freecad.org) 1.0. From the repo root:

```
python base/make/build.py --fold 41
```

It has only been run on Windows so far. If it can't find KiCad's or FreeCAD's own Python, pass `--kicad-python` or `--freecad-python`.

That adds `Thumb_tray_left_fold41`, `Thumb_tray_right_fold41` and `Leg_fold41`, and leaves the other files alone.

## Changing it

`make/build.py` redraws everything from the board file, so run it again without `--fold` if the outlines, holes or screws move.

Every dimension is in `make/sizes.py`, with a comment on what it does. Some require additional context:

| What | Setting | Notes |
|---|---|---|
| Plate thickness | `PLATE` | Plates grow downwards, so take twice the extra thickness off `STOWED_GAP` |
| Outer feet | `CORNER` | Shares the main board's rounded corners, so this has to be that radius plus `OVERHANG` |
| Thumb feet | `THUMB_CORNER_FOOT`, `THUMB_FAR_FOOT` | Moving the corner foot changes the tent and leg length. The far foot's distance from the fold is calculated so the keyboard can't rock |
| Cups for the domes | `CUP_DEPTH`, `CUP_WALL`, `CUP_ROOM` | Also sets how wide the feet are |
| Tooth width | `TOOTH_WIDTH` | At 30° the teeth and the walls between notches are equally strong |
| Barrel fillet | `BARREL_FILLET` | Above 5 mm it runs over a notch and leaves a razor-thin wall |
| Fastener clearances | `M4_NUT`, `M4_HEAD`, `M3_NUT`, `M2_NUT`, `HINGE_BORE` | Keep the hex pockets narrower than the corners of the nut or bolt head, or it can turn. `HINGE_BORE` is the hinge bolt's clearance hole |

Two things are elsewhere. `OUT` in `make/position.py` is the thumb's distance from the fold. The place and angle of each star and tilde on the knob are in `make/start/marks.json`. Keep the lines and gaps at 0.8 mm or more if you replace it with a different design (JLC3DP's minimum detail for MJF).

All of these change the main tray, except the knob's settings, `M4_HEAD` and `M2_NUT`. `make/start/pose.json` holds the hinge line and board positions that everything is measured from.

The build script runs basic geometry and interference checks and exits on failure. For the full checks, run `make/export_models.py base/out` with KiCad's Python, then the scripts in `make/checks` (usage is at the top of each file). The ones in `make/checks/strength` are rough estimates.

## License

Copyright 2026 Harsh Patel, licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) ([LICENSE.txt](LICENSE.txt)). The star and tilde on the knob are modeled after the ones from [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) Bold (SIL OFL 1.1).
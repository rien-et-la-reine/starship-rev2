# Rev.2 base

A printed base for Starship rev.2: a flat tray under each main board, and a hinged tray for the thumb.

**Nothing here has been printed or tried yet, so use it at your own risk.** The parts have only been checked against 3D models, and some sizes in those, like the switch sockets and splitkb's puck, are estimates. Print and test one half before you print both. The base is provided as is, with no warranty.

It was made with heavy use of Claude Opus 5.6 working from my original Rev.1 base with extensive manual review as well as some simulation testing. (basically I used AI to bypass running FreeCAD on my laptop because making a hinge assembly in a slideshow seemed like a pain)

The thumb locks in three positions with one knob:

| Position | Thumb fold | Tent | Leg |
|---|---|---|---|
| Typing | 57° | 15.6° | `Leg` |
| Flat on the desk | 0° | 0° | `Flat_foot` |
| Stowed | 180°, under the main tray | n/a | either one |

## What to print

The STEP files in this folder:

| File | Quantity |
|---|---|
| `Main_tray_left`, `Main_tray_right` | 1 each |
| `Thumb_tray_left`, `Thumb_tray_right` | 1 each |
| `Leg` | 2 |
| `Flat_foot` | 2 |
| `Hinge_knob` | 2 |

It's designed for MJF nylon (PA12) from a printing service. The plates are 4.5 mm thick (2.4 mm around the puck), and the walls around the nuts are at least 1.2 mm and mostly 1.5 mm or more. A few small edges are thinner, so you may still get a thin wall warning. The nut pockets and bolt holes are 0.4 to 0.6 mm oversize, because small holes tend to print tight in MJF. Other printers and materials haven't been considered, and again, this hasn't been ordered yet.

## Hardware for both halves

| Part | Quantity | Where |
|---|---|---|
| M4 x 50 hex-head bolt, full thread (DIN 933) | 2 | hinge, head sits in the printed knob |
| M4 nut (DIN 934) | 2 | hinge, in the end of the barrel |
| M3 x 20 socket-head bolt (DIN 912) | 2 | legs |
| M3 x 8 hex-head bolt (DIN 933) | 2 | flat feet |
| M3 nut (DIN 934) | 4 | 1 in each main tray, 1 in each leg |
| M2 x 8 socket-head screw (DIN 912) | 8 | thumb boards, with the stabilizer plate (M2 x 6 without it) |
| M2 x 12 socket-head screw (DIN 912) | 8 | main boards, while there is no puck |
| M2 nut (DIN 934) | 16 | 8 thumb, 8 main (the main ones only without a puck) |
| M2 washer, 5 x 0.3 mm (DIN 125) | 16 | 8 under the main spacers, 8 under the main nuts (those only without a puck) |
| M2 spacer, 4 mm long, 4 to 5 mm wide, no thread | 8 | main boards |
| M2 spacer, 1 mm long | 8 | thumb boards, under the stabilizer plate |
| Stick-on rubber dome, 11.2 x 5.1 mm (such as 3M SJ5003) | 12 | 4 fixed feet, 1 leg and 1 flat foot per half |
| TRRS cable, 4-pole, right-angle at the thumb end | 2 | plug that sticks out of the jack by up to about 12 mm, and up to 9 mm wide |

The M2 screw heads can't be wider than 3.8 mm or taller than 2 mm. On the main boards they sit between switches and under the keycaps, with only about 0.35 mm to the nearest switch, so measure yours: heads with ridged sides can be close to 4 mm wide.

All 12 domes need to be the same height and at least 4.6 mm tall, or the hinge knob can touch the desk when the thumb is flat. They also need to be round, close to half a ball, and no wider than about 11.4 mm to fit the cups in the feet and legs, which are 11.6 mm inside. 3M allows its domes to be 0.5 mm over or under size, so measure yours before you order the prints. If they're wider, raise `CUP_ROOM` (see [Changing it](#changing-it)). The thumb feet lean 22° outwards so their domes sit straighter on the desk when tented, and that means they rest on the side of the dome when flat.

**With splitkb tenting pucks:** use M2 x 8 on the main boards instead of M2 x 12, and leave out the 8 nuts and 8 washers under the main trays. splitkb advises no more than 3 mm of thread in the puck, and this gives 2.1 mm. The 4 mm screws that come with the puck are too short here.

**Tools:** 1.5 mm and 2.5 mm hex keys (the 2.5 mm one with at least 18 mm of reach), a 4 mm spanner or nut driver, tweezers, superglue, isopropyl alcohol and calipers.

## Putting it together

- Glue the M3 nut into each main tray before the board goes on, with the glue kept out of the threads. Nothing else holds it while the leg is off.
- Main board, from the top: M2 x 12 screw, board, 4 mm spacer, washer, tray, washer, nut. The keycaps have to be off to reach the screws.
- Thumb board, from the top: M2 x 8 screw, stabilizer plate, 1 mm spacer, board, tray. The nuts slide into the tray's posts from the side.
- Hinge: glue the bolt's head into the knob, and put the M4 nut in the open end of the main tray's barrel. The bolt goes in from the front.
- Fit the bolts in the legs and flat feet before you stick their domes on, because the dome covers the bolt.
- Every foot and leg ends in a shallow cup for its dome. On the trays, push each dome against the side of the cup nearest the hinge when you stick it on. When tented, the desk pushes the domes that way, so the cup's wall holds them instead of the glue.
- The domes stick best if you wipe the cups with isopropyl alcohol first, press the domes in firmly and leave them for up to 3 days before folding or carrying the base. 3M doesn't list nylon among the plastics it tested. The SJ5003 has a rubber glue that gripped difficult plastics better in 3M's tests than the clear SJ5303, but it weakens in heat, so don't leave the keyboard in a hot car.
- To fold the thumb, loosen the knob, slide the thumb about 1.6 mm towards you along the hinge, turn it, then slide it back and tighten. The plug clears the trays when stowed, so the cable can stay in if it has enough slack.
- Don't carry the keyboard or lean on it by the thumb. The hinge teeth are the weakest part. By a rough simulation they'd break at about 2 to 3 kg of push on the outer thumb key.

## Another typing angle

The hinge teeth are on the main tray, so another angle only needs a new thumb tray and leg. The fold can be 34° to 57°, and the tent follows it: 34° gives 9.9°, 41° gives 11.8° and 50° gives 14.0°. The script needs Python 3.9 or newer, [KiCad](https://www.kicad.org) 10 and [FreeCAD](https://www.freecad.org) 1.0. From the repo's folder:

```
python base/make/build.py --fold 41
```

On macOS and Linux the command may be `python3`. The script has only been run on Windows so far. If it can't find KiCad's or FreeCAD's own Python, give the path with `--kicad-python` or `--freecad-python`.

That adds `Thumb_tray_left_fold41`, `Thumb_tray_right_fold41` and `Leg_fold41`, and leaves the other files alone.

## Changing it

`make/build.py` redraws everything from the board file, so run it again without `--fold` if the outlines, holes or screws move.

Every size is in `make/sizes.py`, with a note on what it does. These are the ones with a catch:

| What | Setting | The catch |
|---|---|---|
| Plate thickness | `PLATE` | Plates grow downwards, so take twice the extra thickness off `STOWED_GAP` |
| Outer feet | `CORNER` | They share the main board's rounded corners, so this has to be that radius plus `OVERHANG` |
| Thumb feet | `THUMB_CORNER_FOOT`, `THUMB_FAR_FOOT` | Moving the corner foot changes the tent and the leg's length. The far foot's distance from the fold is worked out so that the keyboard can't rock |
| Cups for the domes | `CUP_DEPTH`, `CUP_WALL`, `CUP_ROOM` | They also set how wide the feet are |
| Tooth width | `TOOTH_WIDTH` | At 30° the teeth and the walls between notches are equally strong |
| Barrel fillet | `BARREL_FILLET` | Above 5 mm it runs over a notch and leaves a razor-thin wall |
| Room around the nuts and hinge bolt | `M4_NUT`, `M4_HEAD`, `M3_NUT`, `M2_NUT`, `HINGE_BORE` | Keep the pockets narrower than their nuts' corners, or the nuts will turn |

Two things are elsewhere. `OUT` in `make/position.py` is the thumb's distance from the fold. The place and angle of each star and tilde on the knob are in `make/start/marks.json`. Keep the tildes apart so two of them never read as SS, and keep the lines and gaps at 0.8 mm or more, which is JLC3DP's minimum detail for MJF.

All of these change the main tray, except the knob's settings, `M4_HEAD` and `M2_NUT`. `make/start/pose.json` holds the hinge line and board positions that everything is measured from.

The build stops if a part is broken, loose or too close to the puck. For the full checks, first run `make/export_models.py base/out` with KiCad's python, then the scripts in `make/checks`. Each one says at the top how to run it, and a half is `base/out/L` or `base/out/R`. `make/checks/strength` has rough stress estimates, which leave out friction, creep, drops and print flaws.

## License

Everything in this folder (the models, scripts and text) is Copyright 2026 Harsh Patel and licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The star and tilde on the knob are drawn after the ones in [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) Bold, which is under the SIL OFL 1.1. You can share and change it, including commercially, if you give credit and share your version under the same license. The full text is in [LICENSE.txt](LICENSE.txt).

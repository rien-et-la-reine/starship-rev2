# Rev.2 travel case

An aluminum box for Starship rev.2, cut flat from two sheets, then folded and screwed together by hand. Closed, it's 146 x 237 x 63 mm, and the cord's hook stands out about 4 mm more on one side.

![Render of the case three times: with foam, spacers and both legs in, with both halves packed, and closed with a black cord hooked over the lid](../images/case.jpg)

*This is a render. The TRRS cables aren't shown, and the cord is only drawn on the closed box.*

**Nothing here has been made or tested yet, so use it at your own risk.** The files were made with AI and though it was supervised and reviewed manually, the fit has only been checked against 3D models for now.

It holds both halves stowed, with the flat feet on, both legs and both TRRS cables, but no USB cable. **The TRRS cables have to be unplugged**, because there's no room for plugs beside the keyboard. Their pockets fit a coil about 80 mm long and up to 24 mm thick by itself, but with a 9 mm wide plug it should be nearer 20, because the plug has to get past it.

## What to order

| Part | Quantity |
|---|---|
| `Case_base.dxf`, in 0.063 in (1.6 mm) 5052-H32 aluminum, deburred, clear anodized (type II) while flat | 1 |
| `Case_lid.dxf`, the same | 1 |
| `Fold_test.dxf`, the same metal: one clear anodized, one left bare | 2 |
| Stainless M3 x 4 button-head screw (ISO 7380). Plain steel can rust | 8 |
| ABS or 3D printed spacer, 22 mm tall, 12 mm wide. Many others are nylon, which epoxy holds badly | 6 |
| Firm closed-cell foam, 10 mm thick, at least 140 x 230 mm | 2 |
| Soft closed-cell foam, 2 mm thick, 12 x 12 in (305 x 305 mm) | 1 |
| Shock cord, 3 mm (1/8 in) thick | about 65 cm |
| Rubber grommet, 1/8 in opening, for a 1/4 in hole in 1/16 in metal, 11/32 in wide and 3/16 in thick | 2 |
| Electrical tape, two-part epoxy and foam glue | |

## Before you order the metal

**Measure a real half.** Print the base, put one half together with its keycaps and flat foot, unplug the TRRS cable and fold the thumb under. It should be within 1 mm of 131 x 110 x 53 mm. If it isn't, change `INSIDE` and build the files again (see [Changing it](#changing-it)).

A [cardboard mockup](Cardboard_mockup.pdf) is provided in case you want to test fit. Print it and the [foam template](Foam_template.pdf) at 100% and score and fold at the dashed lines. Lay the foam template at the bottom to check everything lines up where it needs to. Note that without the spacers, the keyboard sits 3.4 mm lower than in the real case.

## Ordering the metal

- **Order the two test strips first.** Only a real fold shows if the metal between the slots cracks.
- The files are in mm. The shop's preview should show 259.4 x 350.4 mm for the base and 181.4 x 272.4 mm for the lid.
- Check that the shop can cut 1.2 mm wide slots with 3 mm of metal between them.
- Ask for the anodizing to be done flat, with the parts hung by their holes.

## Folding

The patterns are seen from the inside, so every fold goes towards you. **Make each fold once, in one direction**, because bending back and forth cracks the metal.

- The inside block has to fit between the parts already folded: at most 130 mm long for the base's short walls, 200 mm for its long walls and 230 mm for the lid's long sides. The other one should be as long as the fold, up to about 235 mm.

1. **Test strips:** fold the bare one, then the anodized one. Measure both sides of the fold on the outside, add them up and take off 80. You should get 2.0 to 2.8 mm. Then look at the three bridges, the metal left beside the slots, with a magnifier. Fine surface lines are OK. If the size is off or a bridge is cracked deeply or through, stop.
2. **Edges:** with the parts still flat, smooth the hook's edges. File the sharp corners too, about 4 mm up from the fold at each end of the base's long walls and the lid's long sides.
3. **Holes:** clear the base's eight 2.5 mm holes with the drill and tap them M3. Leave the bigger ones alone.
4. **Base:** fold the four tabs, then the short walls, then the long walls. Keep the tabs' blocks off the long walls, which are only 2.7 mm away. Put in the screws from the outside.
5. **Hook:** bend it out with pliers, once, until its end stands out about 6 mm from the wall.
6. **Lid:** fold the short sides, then the long sides.

Before you glue anything, put the lid on and check that the cord catches behind the hook.

## Fitting it out

1. Push in the grommets. Cover the inside of each tab and its screw tips with electrical tape, so a screw can't scratch the board when a half goes in or out.
2. Cut the foam with `Foam_template.pdf`: two floor pieces from the 10 mm foam, and both pads and the four wall strips (two long, two short) from the 2 mm foam. For a cutting service, order two of `Foam_floor.dxf`.
3. Glue in the floor pad, then the two floor pieces, all the same way up as the template, with the knot pocket behind the grommets. Mark the top end, where the left half goes.
4. Roughen both ends of each spacer, then glue them straight to the metal in the round holes with epoxy.
5. Glue the wall strips 22 mm up from the floor, level with the top of the floor foam, and 17 mm from each corner, and the other pad in the middle of the lid. Let the epoxy and glue set.
6. Put the lid on, hook the middle of the cord, and mark both ends where they reach the grommets. Take the lid off, thread the ends in from outside, and knot each one about 30 mm nearer the loop than its mark, so the cord has to stretch to reach the hook. The knots go in their pocket.

## Packing it

1. Unplug both TRRS cables, and switch off each half. Otherwise a pressed key would keep waking it and drain the battery.
2. Put the legs and cables in their pockets. The left cable's straight ends go in the two channels. Lay the right cable's coil on the side nearer the right half, because there's less height on the other side.
3. Put in the left half at its marked end, then the right half, with the thumbs folded under and the keycaps up. To put a half in or lift it out, put a finger in each of its two cutouts, beside the hinge and under the front edge, and lift evenly, not by the keycaps.
4. Put the lid on, and pull the cord over it and under the hook.

## Changing it

Every size is in `make/sizes.py`, with a note on what it does. `INSIDE` is the room inside: across, along and up. The halves lie end to end, so a half that's 1 mm longer in the 110 mm direction needs 2 mm more along. The cable pockets and finger cutouts don't follow it, and the fit check doesn't cover the cables.

`make/build.py` makes all the files again and checks that the keyboard fits. It needs Python 3.9 or newer and [FreeCAD](https://www.freecad.org) 1.0. From the repo's folder:

```
python case/make/build.py
```

- The fit check compares the case with the base's 3D models, so run `base/make/build.py` first, then `base/make/export_models.py base/out` with KiCad's Python.
- If the base has changed, add `--measure` to measure it again, which needs [KiCad](https://www.kicad.org) 10.

The STEP files are for checking sizes, not for cutting, because they leave out the slots.

## License

Everything in this folder is Copyright 2026 Harsh Patel and licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), like the base. The full text is in [base/LICENSE.txt](../base/LICENSE.txt).

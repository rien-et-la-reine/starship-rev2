# Rev.2 keycaps

Printable keycaps for Kailh Choc v2 switches, along with the script that draws them.

**Use these keycaps at your own risk.** They were made almost entirely by an AI agent from a description, with very minimal human involvement. None of them have been printed or tried on a real switch, and the fit has only been checked against 3D models. They're provided as is, with no warranty.

## Print a test first

Real switches, printers and materials vary, so print `Stem_fit_test.stl` before a full set. It has four 1u caps with different stem slots, marked with dots on the front wall:

| Dots | Slot width |
|---|---|
| 1 | 1.30 mm |
| 2 | 1.34 mm |
| 3 | 1.38 mm |
| 4 | 1.42 mm |

Pick the one that grips the switch and still presses all the way down. The caps in this folder use 1.35 mm, and the last section shows how to change it.

- **The stem is the thinnest part.** Its wall is only about 0.64 mm at the ends of the cross slot. Some printing services won't accept that, so check their minimum before you order.
- **The 2u caps are the least certain.** They're made for the Kailh CPG1353G24D01 stabilizer, but were checked against a stabilizer model that was estimated from photos.

## The three sets

| Set | Caps | Where | Shape |
|---|---|---|---|
| Flat | 13 | this folder | flat top |
| Scooped | 14 | `scooped` | shallow dip from side to side, 0.55 mm deep |
| Thumb | 10 | `thumb_convex` | low dome, 0.65 mm high |

- Every set has 1u, 1.25u, 1.5u, 1.75u and 2u caps, both level and tilted. The tilt is 7° for the finger caps and 5° for the thumb caps.
- The flat and scooped sets also have three 1u homing caps for the index fingers, with a raised bar, star or tilde.
- The STEP files are placed where the caps sit on the board. The files in `stl` are the same 37 caps, moved down so they're ready to slice.
- The board's 3D view uses the flat set.
- `Tilt_test_8_12_15.stl` is a print of seven caps for comparing tilts. One dot is 8°, two is 12°, three is 15°, and the flat one has none. There's a flat version here and a scooped one in `scooped`.

## Recommended mix for 36 keys

| Cap | Quantity | Where |
|---|---|---|
| `scooped/Blank_1.00u_tilted` | 20 | top and bottom rows, high side away from the home row |
| `scooped/Blank_1.00u_flat` | 8 | home row |
| `scooped/Homing_1.00u_star` | 1 | left index finger |
| `scooped/Homing_1.00u_tilde` | 1 | right index finger |
| `scooped/Blank_1.00u_col_tilted` | 2 | outer pinky keys, high side facing out |
| `thumb_convex/Thumb_1.50u_convex` | 2 | thumb key closer to the fingers |
| `thumb_convex/Thumb_2.00u_convex_tilted` | 2 | thumb key farther from the fingers, with the stabilizer |

- `Blank_1.00u_col_tilted` leans 6° sideways, so the dip still runs the same way as on the other keys.
- For a 1.25u and 1.75u thumb pair, use those sizes from any set.
- The thumb caps were drawn for a thumb folded at 40°, and the [rev.2 base](../base/README.md) holds it at 57° for typing. They still fit. The tilted ones lean 5° back towards your hand, so use the level ones if you want the full angle.

## Printing

These are suggestions, not tested settings.

- **Resin:** tilt the caps 30° to 45°.
- **Filament:** stand each cap on its back wall for the smoothest top. Upright also works, but tilted and curved tops will show layer lines.

## Changing them

Everything here needs [FreeCAD](https://www.freecad.org) 1.0.

**In FreeCAD:** open `Starship_Keycap.FCStd` (scooped), `Starship_Keycap_Flat.FCStd` or `Starship_Thumb_Convex.FCStd`, select `VarSet` in the model tree and change the numbers. If `TopRimFillet` shows an error after a big change to a scooped cap, open it and select the top edge again, or use the script instead.

**With the script:** run these from this folder in PowerShell. This makes one cap with a tighter stem and a 10° tilt, in a new folder:

```powershell
& "C:\Program Files\FreeCAD 1.0\bin\python.exe" make_keycaps.py --out my_caps --style scooped --cap Blank_1.00u_tilted --setting slot_width=1.32 --setting tilt_row=10
```

This makes every cap for 18 x 17 mm Choc spacing, with shorter sides so they clear the switch:

```powershell
& "C:\Program Files\FreeCAD 1.0\bin\python.exe" make_keycaps.py --pitch choc --out choc_caps
```

Without `--out`, it replaces the files in this folder. Leave out `--cap` to make whole sets, and add `--no-stl` or `--no-fcstd` to skip those files. All the settings are listed at the top of the script.

The script stops if a cap comes out broken, has too thin a top, or would hit the switch when pressed.

## License

[CC0](../starship.3dshapes/LICENSE.txt). The caps were drawn from scratch, so you can use, change and sell them without asking.

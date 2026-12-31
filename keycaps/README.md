# Rev.2 keycaps

Printable keycaps for Kailh Choc v2 switches, along with the script that draws them.

**Use these keycaps at your own risk.** They were made almost entirely by an AI agent from a description, with very minimal human involvement. None of them have been printed or tried on a real switch, and the fit has only been checked against 3D models. They're provided as is, with no warranty.

## Print a test first

Real switches, printers and materials vary, so print `Stem_fit_test.stl` before a full set. It has six level 1u caps, covering three stem thicknesses and two slot widths. Hold a cap with its row of dots facing you to read it:

| Dots in front | Stem diameter | Thinnest stem wall |
|---|---|---|
| 1 | 5.20 mm | 0.40 mm |
| 2 | 5.30 mm | 0.45 mm |
| 3 | 5.40 mm | 0.50 mm |

A dot on the right side means the wider 1.48 mm slot. No dot there means 1.42 mm.

Pick the thickest stem that goes on without force, with the slot that grips the switch and still presses all the way down. [Kailh's drawing](https://p.globalsources.com/IMAGES/PDT/SPEC/756/K1236877756.pdf) gives 5.50 mm inside the ring around the switch's stem. The switch's cross is 1.30 mm thick and 4.00 mm long. These caps use a 5.30 mm stem with a 1.45 x 4.15 mm slot, loose on purpose because small openings tend to print undersize in MJF: a loose cap can be packed out with a bit of thin tape, but a tight slot is hard to file. To change them, use `stem_diameter` and `slot_width` as shown in [Changing them](#changing-them).

- **The stem is the thinnest part.** At the corners of the cross slot its wall is only about 0.45 mm. Some printing services won't accept that, so check their minimum before you order.
- **The 2u caps are the least certain.** They're made for the Kailh CPG1353G24D01 stabilizer, but were checked against a stabilizer model that was estimated from photos. In that model the stabilizer's cross is only about 1 mm thick, so the outer posts may be loose. If you can measure yours, set `stab_slot_width` to about 0.05 mm more.

## The caps

There are thirteen caps in `plinth`, each with a raised, soft-cornered top on a lower skirt.

| Cap | Top |
|---|---|
| `Plinth_1.00u_flat` | level saddle: left and right edges 0.5 mm up, front and back 0.15 mm down |
| `Plinth_1.00u_tilted` | the same saddle, tilted 13° |
| `Plinth_Homing_1.00u_bar` | the level cap with a raised bar for the index fingers |
| `Plinth_Homing_1.00u_star` | the same with the star from the board's `STAR*SHIP~` wordmark |
| `Plinth_Homing_1.00u_tilde` | the same with the wordmark's tilde |
| `Plinth_Thumb_*_flat` | level round bowl, 0.4 mm deep, in 1.25u, 1.5u, 1.75u and 2u |
| `Plinth_Thumb_*_tilted` | the same bowl, tilted 5°, in the same four sizes |

For 36 keys, print:

| Cap | Quantity | Where |
|---|---|---|
| `Plinth_1.00u_tilted` | 22 | top and bottom rows, high side away from the home row, and the outer pinky keys, turned so the high side faces out |
| `Plinth_1.00u_flat` | 8 | home row |
| `Plinth_Homing_1.00u_star` | 1 | left index finger |
| `Plinth_Homing_1.00u_tilde` | 1 | right index finger |
| `Plinth_Thumb_1.50u_flat` | 2 | thumb key closer to the fingers |
| `Plinth_Thumb_2.00u_tilted` | 2 | thumb key farther from the fingers, with the stabilizer |

- A 1.25u and 1.75u thumb pair fits the same space.
- For plain bars, print two of `Plinth_Homing_1.00u_bar` instead of the star and tilde. The marks stand 0.45 mm high.
- Print the STL files, which are already moved down so they're ready to slice. The STEP files are the same caps placed where they sit on the board, and the board's 3D view uses them.
- To compare tilts before you print a set, make `Plinth_tilt_test_11_13_15.stl` with the script's `--tests` option. It has seven caps: one dot is 11°, two is 13°, three is 15°, and the level one has none.

## Printing

These are suggestions, not tested settings.

- **Resin:** tilt the caps 30° to 45°.
- **Filament:** stand each cap on its back wall for the smoothest top. Upright also works, but tilted and curved tops will show layer lines.

## Changing them

The caps come from `make_plinth.py`. It needs Python with numpy and scipy, and the Python inside [FreeCAD](https://www.freecad.org) 1.0 has both. Run it from this folder in PowerShell. This makes the whole set with a wider slot and a taller plinth, in a new folder:

```powershell
& "C:\Program Files\FreeCAD 1.0\bin\python.exe" make_plinth.py --out my_caps --setting slot_width=1.48 --setting plinth_height=2.1
```

Add `--cap` and a name to make one cap, `--tests` to make the stem and tilt tests too, or `--step` to save the STEP files as well. Use `--step` when you change the caps in this folder, so the board's 3D view matches. Without `--out`, it replaces the files here. All the settings are at the top of the script. It stops without saving anything if a setting is out of range or a cap comes out broken.

## License

[CC0](../starship.3dshapes/LICENSE.txt). The caps were drawn from scratch, so you can use, change and sell them without asking.

# Starship rev.2 pin map

One GPIO per key, switch to ground, no diodes. Rev.1's pin numbers don't apply here. The firmware that uses these pins is in [zmk-starship-rev2](https://github.com/rien-et-la-reine/zmk-starship-rev2).

Legends are the keymap's base layer. Switch numbers are the ones in `starship.kicad_sch`: 2xx left main, 3xx left thumb, 4xx right main, 5xx right thumb.
Numbers in the last column are ZMK `&pro_micro` pins (checked against ZMK v0.3, the version the firmware uses).

## Left half

| # | Key | Switch | GPIO | pro_micro |
|---|---|---|---|---|
| 0 | W | S213 | P1.04 | 8 |
| 1 | E | S214 | P1.00 | 6 |
| 2 | R | S215 | P0.20 | 3 |
| 3 | T | S216 | P0.17 | 2 |
| 4 | Q | S204 | P1.13 | 15 |
| 5 | S | S206 | P0.31 | 21 |
| 6 | D | S208 | P0.24 | 5 |
| 7 | F | S210 | P1.06 | 9 |
| 8 | G | S212 | P0.11 | 7 |
| 9 | - _ | S201 | P0.29 | 20 |
| 10 | A | S203 | P1.15 | 18 |
| 11 | X | S205 | P1.11 | 14 |
| 12 | C | S207 | P0.10 | 16 |
| 13 | V | S209 | P0.22 | 4 |
| 14 | B | S211 | P0.09 | 10 |
| 15 | Z | S218 | P0.02 | 19 |
| 16 | Space | S322, thumb board | P0.06 | 1 |
| 17 | Tab | S323, thumb board | P0.08 | 0 |

## Right half

| # | Key | Switch | GPIO | pro_micro |
|---|---|---|---|---|
| 0 | Y | S416 | P0.31 | 21 |
| 1 | U | S415 | P1.15 | 18 |
| 2 | I | S414 | P0.29 | 20 |
| 3 | O | S413 | P0.10 | 16 |
| 4 | H | S412 | P1.11 | 14 |
| 5 | J | S410 | P1.13 | 15 |
| 6 | K | S408 | P0.09 | 10 |
| 7 | L | S406 | P1.04 | 8 |
| 8 | P | S404 | P0.11 | 7 |
| 9 | N | S411 | P0.02 | 19 |
| 10 | M | S409 | P1.06 | 9 |
| 11 | , | S407 | P0.08 | 0 |
| 12 | . | S405 | P0.22 | 4 |
| 13 | ; | S403 | P1.00 | 6 |
| 14 | ' | S401 | P0.20 | 3 |
| 15 | / | S418 | P0.24 | 5 |
| 16 | Backspace | S522, thumb board | P0.06 | 1 |
| 17 | Enter | S523, thumb board | P0.17 | 2 |

## Thumb link

| Jack contact | Net |
|---|---|
| Tip | ground |
| Ring 1 | reach key |
| Ring 2 | rest key |
| Sleeve | ground |

## Battery port

- Fit the connector on the top face with its slots facing up, on both halves.
- The + pad is the upper one (controller side) on the left half and the lower one (P side) on the right half. Both boards mark + beside its pad.
- Don't copy the right rev.1 half, where the connector is soldered upside down. On rev.2 that would reverse the battery.
- In the schematic, pin 1 is - and pin 2 is +.
- Check polarity at the pads with a meter before fitting the controller.

# Starship rev.2 pin map

One GPIO per key, switch to ground, no diodes. Read back from the finished copper, not from the net names.
The controllers sit on the front with the component side facing the board. Rev.1 had them component side up, so its pin numbers don't apply here.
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

- Fit the connector on the top face with its slots facing up, on both halves. That is how the left rev.1 half is built.
- The + pad is the upper one (controller side) on the left half and the lower one (P side) on the right half. Both boards mark + beside its pad.
- The connector on the right rev.1 half is soldered upside down, which suited the first rev.1 file. Rev.2 uses the corrected pads, so copying that would reverse the battery.
- In the schematic, pin 1 of the battery connector is - and pin 2 is +. That is KiCad's numbering, and the pads themselves have not moved.
- Check polarity at the pads with a meter before fitting the controller.

## Scan pins for ZMK

Same order as the tables above. This is only the pin list. The full shield and keymap are in [zmk-starship-rev2](https://github.com/rien-et-la-reine/zmk-starship-rev2), and haven't been tested on real boards yet.

`starship_rev2_left.overlay`
```dts
&kscan0 {
	input-gpios
		= <&pro_micro 8 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* W */
		, <&pro_micro 6 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* E */
		, <&pro_micro 3 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* R */
		, <&pro_micro 2 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* T */
		, <&pro_micro 15 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* Q */
		, <&pro_micro 21 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* S */
		, <&pro_micro 5 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* D */
		, <&pro_micro 9 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* F */
		, <&pro_micro 7 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* G */
		, <&pro_micro 20 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* - _ */
		, <&pro_micro 18 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* A */
		, <&pro_micro 14 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* X */
		, <&pro_micro 16 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* C */
		, <&pro_micro 4 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* V */
		, <&pro_micro 10 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* B */
		, <&pro_micro 19 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* Z */
		, <&pro_micro 1 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* Space */
		, <&pro_micro 0 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* Tab */
		;
};
```

`starship_rev2_right.overlay`
```dts
&kscan0 {
	input-gpios
		= <&pro_micro 21 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* Y */
		, <&pro_micro 18 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* U */
		, <&pro_micro 20 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* I */
		, <&pro_micro 16 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* O */
		, <&pro_micro 14 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* H */
		, <&pro_micro 15 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* J */
		, <&pro_micro 10 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* K */
		, <&pro_micro 8 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* L */
		, <&pro_micro 7 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* P */
		, <&pro_micro 19 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* N */
		, <&pro_micro 9 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* M */
		, <&pro_micro 0 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* , */
		, <&pro_micro 4 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* . */
		, <&pro_micro 6 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* ; */
		, <&pro_micro 3 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* ' */
		, <&pro_micro 5 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* / */
		, <&pro_micro 1 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* Backspace */
		, <&pro_micro 2 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>	/* Enter */
		;
};
```

# SPDX-License-Identifier: CC-BY-SA-4.0
"""Every size in the base that you might want to change, in mm and degrees unless it says otherwise."""

# trays. Thicker trays grow downwards: take twice the extra off STOWED_GAP, so the hinge stays where it is
PLATE = 4.5
BOARD = 1.6
BOARD_GAP = 4.3             # between a tray and its board
STOWED_GAP = 3.2            # between the trays when the thumb is stowed
OVERHANG = 0.5              # the trays stick out this far past the boards

# hinge, as distances along the fold. 0 is where the two halves of the barrel meet
BARREL = PLATE + STOWED_GAP / 2     # radius, level with the top of both trays
BARREL_ENDS = (-25.9, 22.3)
FACE_GAP = 0.25             # between the two halves when locked
SLIDE = 1.6                 # how far the thumb slides to unlock
CLEARANCE = 0.5             # around moving parts
BARREL_FILLET = 4.5         # from the barrel to the tray's underside. Above 5 it runs over a notch and leaves a razor-thin wall

# hinge teeth. 30 wide is the balance point: wider teeth thin the wall between the thumb's two pairs of notches
TOOTH_WIDTH = 30.0          # degrees
TOOTH_SLOPE = 35.0          # degrees
TOOTH_HEIGHT = 1.28
NOTCH_DEPTH = 1.5
TOOTH_INSIDE = 3.0          # inner radius
NOTCH_INSIDE = 2.0

# knob. JLC3DP's smallest raised detail in MJF is 0.8 wide and 0.8 high.
# The marks stand 0.15 proud of the barrel, which leaves 0.75 above the desk when flat
KNOB_LENGTH = 11.5
KNOB_RADIUS = 6.25          # outside of the marks
MARK_HEIGHT = 0.8

# room around the hardware. MJF nylon prints small holes tight. These are across the flats. A nut can't turn in a pocket that's
# narrower than its corners, which DIN 934 lets be as small as 7.74 (M4), 6.01 (M3) and 4.32 (M2)
M4_NUT, M4_HEAD, M3_NUT, M2_NUT = 7.5, 7.4, 5.95, 4.25
HINGE_BORE = 4.6

# domes: 3M Bumpon SJ5003. Each sits in a cup at the end of a foot
DOME_WIDTH, DOME_HEIGHT = 11.2, 5.1
CUP_DEPTH, CUP_WALL, CUP_ROOM = 1.2, 1.2, 0.2
PEG = DOME_WIDTH / 2 + CUP_ROOM + CUP_WALL      # outside radius of a foot at its cup
FOOT_DROP = 8.0 - PLATE     # from a tray's underside to its domes

# feet and legs
CORNER = 6.8 + OVERHANG     # radius of the outer feet, which is the main board's corner radius plus the overhang
THUMB_CORNER = 5.0          # radius of the thumb tray's outer corner
# the thumb's feet, as distance from the fold and along it. The far one's distance is worked out so that the keyboard can't rock.
# The corner one reaches past the end of its tray, which keeps that corner off the desk and the foot clear of the stowed puck
THUMB_CORNER_FOOT, THUMB_FAR_FOOT = (35.4, -20.25), 20.0
THUMB_FOOT_LEAN = 22.0      # degrees outwards, so that the domes are pushed less sideways when tented
FOOT_ROUNDING = 3.0         # where the outer feet meet their tray
FOOT_TAPER = 1.0            # how much wider the thumb feet and the flat foot are at the top, added to the radius
THUMB_FOOT_LEDGE = 0.5      # how far the thumb tray reaches past the tops of its feet
LEG_AT = (148.7, -60.2)     # on the board
LEG_RADIUS = 10.0           # at the top. It tapers down to its dome

# the leg's M3 bolt, and the nut in the main tray
LEG_BOLT = 20.0
LEG_NUT_FLOOR, LEG_NUT_HEIGHT = 2.0, 2.4

# splitkb tenting puck
PUCK_RADIUS, PUCK_HEIGHT = 20.55, 6.6
PUCK_WEB = 2.4              # tray left under the puck
PUCK_POSTS = [(19.05, 0), (-19.05, 0), (0, 19.05), (0, -19.05)]     # from its centre

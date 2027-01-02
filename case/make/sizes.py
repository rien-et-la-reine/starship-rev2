# SPDX-License-Identifier: CC-BY-SA-4.0
"""Every size in the travel case that you might want to change, in mm."""

# the sheet, 5052-H32, and its folds
SHEET = 1.6
BEND_DEDUCTION = 2.3        # taken off the flat size at each fold
SLOT_WIDTH = 1.2            # the slots along a fold line
SLOT_LENGTH = 18
BRIDGE = 3.0                # metal left between two slots and at both ends

# the box
INSIDE = (138, 229, 59.8)   # across, along and up
LID_ROOM = 0.8              # between the lid and the base, on each side
LID_DEPTH = 20              # how far the lid's sides come down
RELIEF = 0.8                # the cut where two folds meet
TAB = (14, 44)              # the short walls' tabs: how far they reach along the long wall, and how tall they are
TAB_START = 5               # from the floor to the bottom of a tab
TAB_ROOM = 0.4              # between the long walls and the tabs and short walls, on each side, with room for the coating
WIDEN_AT = 4                # how far up, outside, the long walls start to cover the corners
SCREW_HEIGHTS = (12, 30)    # the two M3 screws in each tab, from the floor
SCREW_FROM_END = 9          # from the end of the box to a screw
SCREW_HOLE = 3.4            # clearance, through the long wall
TAP_HOLE = 2.5              # in the tab, tapped M3
CORNER = 3                  # radius of outside corners
FINGER_NOTCH = (26, 8)      # width and depth, in the lid's short sides
HANG_HOLE = 2.5
HANG_AT = 40                # from the middle to the lid's hanging hole, along the long side

# the shock cord across the middle of the box. Heights are from the outside of the floor
CORD_HOLE = (6.35, 11, 12)  # width of the two holes, how far apart their middles are, and how high up
GROMMET = (8.7, 1.6)        # the rubber grommets in them: width, and how far they stand out on each side
CORD_NOTCH = (16, 3)        # width and depth, in the lid's long sides. A 10 mm band fits too
HOOK = (8, 15, 30)          # width, length, and the height of its top edge, where it's joined to the wall
HOOK_CORNER = 2             # radius of its two free corners
HOOK_ANGLE = 25             # how far it's bent out by hand, in degrees

# inside
SPACER = (12, 22)           # width and height of the spacers under the feet
PAD = 2                     # thickness of the soft foam under the floor foam and inside the lid
LID_PAD_GAP = 2.5           # between the lid's pad and the base's walls, on each side
UNDER_THUMB = 1.4           # between the floor's pad and the thumb keycaps
HALF_GAP = 2.4              # between the two stowed halves
FOAM_LAYER = 10             # thickness of one layer of floor foam
STRIP = (PAD, 22, 48)       # foam along the walls, cut from the pads' foam: thickness, and how far up it starts and stops
FOAM_ROOM = 0.6             # around a leg in its pocket
THUMB_ROOM = 1.0            # around a thumb in its opening
# the pockets for the two coiled TRRS cables, as corners across and along from the middle of the box, before rounding
LEFT_CABLE = [(-47, 86), (-17, 86), (-17, 50), (-5, 50), (-5, 86), (37, 86), (37, 80), (42, 74), (64, 74), (64, 85), (42, 85),
              (37, 90), (37, 110.2), (-47, 110.2)]      # the coil goes in the wide part, and the straight ends in the channels
RIGHT_CABLE = [(-37, -25.5), (47, -25.5), (47, 8.5), (-37, 8.5)]    # the coil goes on the right half's side
CABLE_CORNER = 3            # radius of their corners, except where the foam sticks into them
# the cutouts for a finger beside each hinge, left half first. Each starts and ends inside the thumb's opening, to join it
HINGE_FINGERS = [[(33.2, 24.9), (57, 5), (64.5, 5), (64.5, 24.1), (45.7, 39.9)],
                 [(-44.4, -73.6), (-62.5, -88.8), (-62.5, -107), (-53, -107), (-31.6, -89)]]
# and the ones under each half's front edge, also left half first
FRONT_FINGERS = [[(-46, 12.1), (-22, 12.1), (-22, 35.2), (-46, 35.2)], [(22, -104), (46, -104), (46, -78), (22, -78)]]
FINGER_CORNER = 3           # radius of their corners
KNOTS = (-57, 12)           # the pocket for the cord's knots: how far it reaches in from -x, and along from the middle each way
FOAM_GAP = 0.3              # between the floor foam and the walls, on each side
SPACER_ROOM = 0.4           # added to a spacer's width for its hole in the foam
TAB_NOTCH = (16, 2.5)       # cut from the floor foam's corners for the tabs: length along the long wall, and depth
STRIP_FROM_CORNER = 17      # from a corner of the box to the end of a wall strip, clear of the tabs

# the M3 x 4 button-head screws
SCREW_LENGTH = 4
SCREW_HEAD = (5.7, 1.65)    # width and height

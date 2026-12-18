"""Commands, rules, tables and screen layout shared by the game modules."""

from __future__ import annotations

# Commands the key decoder and the timers hand to the game.
QUIT = 0
RIGHT = 1
LEFT = 2
FALL = 3
SOFT_DROP = 4
HARD_DROP = 5
ROTATE_CW = 6
ROTATE_CCW = 7
HOLD = 8
TOGGLE_BEEP = 9
TOGGLE_COLOR = 10
TOGGLE_HELP = 11
REFRESH_SCREEN = 12
LOCKDOWN = 13
PAUSE = 14
ABORT = 15
NO_COMMAND = -1

# Time for a piece to fall one row at each level:
# (0.8 - ((level - 1) * 0.007))^(level - 1). Index 0 is unused.
FALL_SPEED = [
    1.0,
    1.0,
    0.793,
    0.618,
    0.473,
    0.355,
    0.262,
    0.190,
    0.135,
    0.094,
    0.064,
    0.043,
    0.028,
    0.018,
    0.011,
    0.007,
]
LEVEL_MAX = 15

# Piece types. 0 is an empty cell.
EMPTY = 0
O_PIECE = 1
I_PIECE = 2
T_PIECE = 3
L_PIECE = 4
J_PIECE = 5
S_PIECE = 6
Z_PIECE = 7
PIECE_NAMES = ["", "O", "I", "T", "L", "J", "S", "Z"]

# Facings
NORTH = 0
EAST = 1
SOUTH = 2
WEST = 3

ACTION_NONE = 0
ACTION_SINGLE = 1
ACTION_DOUBLE = 2
ACTION_TRIPLE = 3
ACTION_QUAD = 4
ACTION_SOFT_DROP = 5
ACTION_HARD_DROP = 6
ACTION_TSPIN = 7
ACTION_TSPIN_SINGLE = 8
ACTION_TSPIN_DOUBLE = 9
ACTION_TSPIN_TRIPLE = 10
ACTION_MINI_TSPIN = 11
ACTION_MINI_TSPIN_SINGLE = 12
ACTION_MINI_TSPIN_DOUBLE = 13

# Indexed by ACTION_*
SCORE_FACTOR = [0, 100, 300, 500, 800, 1, 2, 400, 800, 1200, 1600, 100, 200, 300]
SCORE_FACTOR_COMBO = 50
SCORE_FACTOR_SINGLE_LINE_PERFECT_CLEAR = 800
SCORE_FACTOR_DOUBLE_LINE_PERFECT_CLEAR = 1200
SCORE_FACTOR_TRIPLE_LINE_PERFECT_CLEAR = 1800
SCORE_FACTOR_QUAD_PERFECT_CLEAR = 2000

# Lock down rules: Extended Placement (default), Infinite Placement, Classic.
LOCKDOWN_RULE_EXTENDED = 0
LOCKDOWN_RULE_INFINITE = 1
LOCKDOWN_RULE_CLASSIC = 2
LOCKDOWN_ALLOWED_MANIPULATIONS = 15
LOCKDOWN_DELAY = 0.5

# Location and size of the playfield and its border
PLAYFIELD_W = 10
PLAYFIELD_H = 20
PLAYFIELD_X = 18
PLAYFIELD_Y = 2

ERRLOG_Y = PLAYFIELD_Y + PLAYFIELD_H + 2

SCORE_X = 3
SCORE_Y = 6

HELP_X = 52
HELP_Y = 8

NEXT_X = 41
NEXT_Y = 2
NEXT_MAX = 7

HOLD_X = 7
HOLD_Y = 2

CENTER_X = PLAYFIELD_X + PLAYFIELD_W  # a cell is 2 characters wide
CENTER_Y = PLAYFIELD_Y + PLAYFIELD_H // 2 - 1

# Pieces spawn North facing on the 21st and 22nd rows, just above the top
# of the visible playfield.
START_X = 3
START_Y = 21

# At least 3 rows above START_Y
BUFFER_ZONE_Y = 24

# A rotation point marked SKIP is not tried.
SKIP = 99

# MINOS[type][facing] = [x0, y0, x1, y1, x2, y2, x3, y3]; (0, 0) is top left.
MINOS = [
    [[0, 0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 0, 0]],
    # O
    #    .[][]   .[][]   .[][]   .[][]
    #    .[][]   .[][]   .[][]   .[][]
    [[1, 0, 2, 0, 1, 1, 2, 1], [1, 0, 2, 0, 1, 1, 2, 1], [1, 0, 2, 0, 1, 1, 2, 1], [1, 0, 2, 0, 1, 1, 2, 1]],
    # I
    #    . . . .   . .[] .   . . . .   .[] . .
    #   [][][][]   . .[] .   . . . .   .[] . .
    #    . . . .   . .[] .  [][][][]   .[] . .
    #    . . . .   . .[] .   . . . .   .[] . .
    [[0, 1, 1, 1, 2, 1, 3, 1], [2, 0, 2, 1, 2, 2, 2, 3], [0, 2, 1, 2, 2, 2, 3, 2], [1, 0, 1, 1, 1, 2, 1, 3]],
    # T
    #    .[] .   .[] .   . . .   .[] .
    #   [][][]   .[][]  [][][]  [][] .
    #    . . .   .[] .   .[] .   .[] .
    [[1, 0, 0, 1, 1, 1, 2, 1], [1, 0, 1, 1, 2, 1, 1, 2], [0, 1, 1, 1, 2, 1, 1, 2], [1, 0, 0, 1, 1, 1, 1, 2]],
    # L
    #    . .[]   .[] .   . . .  [][] .
    #   [][][]   .[] .  [][][]   .[] .
    #    . . .   .[][]  [] . .   .[] .
    [[2, 0, 0, 1, 1, 1, 2, 1], [1, 0, 1, 1, 1, 2, 2, 2], [0, 1, 1, 1, 2, 1, 0, 2], [0, 0, 1, 0, 1, 1, 1, 2]],
    # J
    #   [] . .   .[][]   . . .   .[] .
    #   [][][]   .[] .  [][][]   .[] .
    #    . . .   .[] .   . .[]  [][] .
    [[0, 0, 0, 1, 1, 1, 2, 1], [1, 0, 2, 0, 1, 1, 1, 2], [0, 1, 1, 1, 2, 1, 2, 2], [1, 0, 1, 1, 0, 2, 1, 2]],
    # S
    #    .[][]   .[] .   . . .  [] . .
    #   [][] .   .[][]   .[][]  [][] .
    #    . . .   . .[]  [][] .   .[] .
    [[1, 0, 2, 0, 0, 1, 1, 1], [1, 0, 1, 1, 2, 1, 2, 2], [1, 1, 2, 1, 0, 2, 1, 2], [0, 0, 0, 1, 1, 1, 1, 2]],
    # Z
    #   [][] .   . .[]   . . .   .[] .
    #    .[][]   .[][]  [][] .  [][] .
    #    . . .   .[] .   .[][]  [] . .
    [[0, 0, 1, 0, 1, 1, 2, 1], [2, 0, 1, 1, 2, 1, 1, 2], [0, 1, 1, 1, 1, 2, 2, 2], [1, 0, 0, 1, 1, 1, 0, 2]],
]

# LOWEST[type][facing]: the lowest mino row of the piece's box.
LOWEST = [
    [0, 0, 0, 0],
    [1, 1, 1, 1],
    [1, 3, 2, 3],
    [1, 2, 2, 2],
    [1, 2, 2, 2],
    [1, 2, 2, 2],
    [1, 2, 2, 2],
    [1, 2, 2, 2],
]

# Super Rotation System: RSHIFTS[type][facing] holds five rotation points,
# each as [ccw_x, ccw_y, cw_x, cw_y]. y grows upwards.
JLSZ_RSHIFTS = [
    [0, 0, 0, 0, 1, 0, -1, 0, 1, 1, -1, 1, 0, -2, 0, -2, 1, -2, -1, -2],
    [0, 0, 0, 0, 1, 0, 1, 0, 1, -1, 1, -1, 0, 2, 0, 2, 1, 2, 1, 2],
    [0, 0, 0, 0, -1, 0, 1, 0, -1, 1, 1, 1, 0, -2, 0, -2, -1, -2, 1, -2],
    [0, 0, 0, 0, -1, 0, -1, 0, -1, -1, -1, -1, 0, 2, 0, 2, -1, 2, -1, 2],
]

NO_RSHIFTS = [[0] * 20, [0] * 20, [0] * 20, [0] * 20]

RSHIFTS = [
    NO_RSHIFTS,
    NO_RSHIFTS,
    [
        [0, 0, 0, 0, -1, 0, -2, 0, 2, 0, 1, 0, -1, 2, -2, -1, 2, -1, 1, 2],
        [0, 0, 0, 0, 2, 0, -1, 0, -1, 0, 2, 0, 2, 1, -1, 2, -1, -2, 2, -1],
        [0, 0, 0, 0, 1, 0, 2, 0, -2, 0, -1, 0, 1, -2, 2, 1, -2, 1, -1, -2],
        [0, 0, 0, 0, -2, 0, 1, 0, 1, 0, -2, 0, -2, -1, 1, -2, 1, 2, -2, 1],
    ],
    [
        [0, 0, 0, 0, 1, 0, -1, 0, 1, 1, -1, 1, SKIP, SKIP, SKIP, SKIP, 1, -2, -1, -2],
        [0, 0, 0, 0, 1, 0, 1, 0, 1, -1, 1, -1, 0, 2, 0, 2, 1, 2, 1, 2],
        [0, 0, 0, 0, -1, 0, 1, 0, SKIP, SKIP, SKIP, SKIP, 0, -2, 0, -2, -1, -2, 1, -2],
        [0, 0, 0, 0, -1, 0, -1, 0, -1, -1, -1, -1, 0, 2, 0, 2, -1, 2, -1, 2],
    ],
    JLSZ_RSHIFTS,
    JLSZ_RSHIFTS,
    JLSZ_RSHIFTS,
    JLSZ_RSHIFTS,
]

# The four corner cells of the T piece's box, as sides A, B, C, D:
# T_SIDES[facing] = [ax, ay, bx, by, cx, cy, dx, dy].
#
# T-Spin: sides A and B + (C or D) touch a surface when it locks down, or
# rotation point 5 put it in place. Mini T-Spin: sides C and D + (A or B).
T_SIDES = [
    [0, 0, 2, 0, 0, 2, 2, 2],
    [2, 0, 2, 2, 0, 0, 0, 2],
    [2, 2, 0, 2, 2, 0, 0, 0],
    [0, 2, 0, 0, 2, 2, 2, 0],
]

EMPTY_CELL = " ."
FILLED_CELL = "[]"
INACTIVE_CELL = "_]"
GHOST_CELL = "░░"
DRY_CELL = "  "

HELP_LINES = [
    "Move Left       ←",
    "Move Right      →",
    "Rotate Left     z",
    "Rotate Right    x, ↑",
    "Hold            c",
    "Soft Drop       ↓",
    "Hard Drop       Space",
    " ",
    "Pause / Resume  TAB, F1",
    "Refresh Screen  R",
    "Toggle Color    C",
    "Toggle Beep     B",
    "Toggle Help     H",
    "Quit            Q, ESCx2",
]

ESC = "\x1b"
BEL = "\x07"
CTRL_C = "\x03"

EXIT_ROW = PLAYFIELD_Y + PLAYFIELD_H + 1

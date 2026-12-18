"""The key decoder: turns the bytes typed at the terminal into commands."""

from __future__ import annotations

import re

from .constants import (
    ABORT,
    CTRL_C,
    HARD_DROP,
    HOLD,
    LEFT,
    NO_COMMAND,
    PAUSE,
    QUIT,
    REFRESH_SCREEN,
    RIGHT,
    ROTATE_CCW,
    ROTATE_CW,
    SOFT_DROP,
    TOGGLE_BEEP,
    TOGGLE_COLOR,
    TOGGLE_HELP,
)

WINDOW = 7

# An arrow with a modifier, such as Ctrl or Shift, in any stage of arriving.
MODIFIED_ARROW = r"\x1b\[1(;[0-9]{1,2}[A-D]?)?\Z"


class KeyDecoder:
    """Turns key bytes into commands.

    Like shtris it keeps the last 7 bytes and matches on how they end, so
    escape sequences need no read timeout. Each byte arrives as the character
    with the same code point.
    """

    def __init__(self) -> None:
        """Start with an empty window."""
        self.window = "-" * WINDOW
        self.stopped = False

    def feed(self, char: str, *, capture: bool) -> int:  # noqa: C901, PLR0911, PLR0912 -- one branch per key, as in shtris
        """Feed one byte and return a command, or NO_COMMAND.

        Ctrl-C (raw mode turns off ISIG) always gives ABORT; other keys count
        only while `capture`. After Q or ESC ESC the decoder stops, as
        shtris's reader does.
        """
        if char == CTRL_C:
            return ABORT
        if self.stopped:
            return NO_COMMAND

        self.window = (self.window + char)[-WINDOW:]
        if not capture:
            return NO_COMMAND

        w = self.window
        if re.search(MODIFIED_ARROW, w) is not None:
            return NO_COMMAND

        if char == "4" or w.endswith("\x1b[D"):
            return LEFT
        if char == "6" or w.endswith("\x1b[C"):
            return RIGHT
        if char in "x159" or w.endswith("\x1b[A"):
            return ROTATE_CW
        if char in "z37":
            return ROTATE_CCW
        if char in "c0":
            return HOLD
        if char == "2" or w.endswith("\x1b[B"):
            return SOFT_DROP
        if char in "8 ":
            return HARD_DROP
        if char == "\t" or w.endswith("\x1bOP"):
            return PAUSE
        if char == "R":
            return REFRESH_SCREEN
        if char == "C":
            return TOGGLE_COLOR
        if char == "B":
            return TOGGLE_BEEP
        if char == "H":
            return TOGGLE_HELP
        if char == "Q" or w.endswith("\x1b\x1b"):
            self.stopped = True
            return QUIT
        return NO_COMMAND

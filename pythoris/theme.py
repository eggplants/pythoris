"""Color themes: the escape sequences that paint each kind of cell."""

from __future__ import annotations

from .constants import EMPTY, ESC


def sgr(codes: str) -> str:
    """Return the Select Graphic Rendition sequence for `codes`."""
    return f"{ESC}[{codes}m"


# Where each piece type is in a theme, which lists the pieces as I J L O S T Z.
THEME_ORDER = [6, 3, 0, 5, 2, 1, 4, 6]


# (cell, ghost) codes of each piece, listed as I J L O S T Z.
SYSTEM_PIECES = [
    ("36;46", "36;49"),  # I: cyan
    ("34;44", "34;49"),  # J: blue
    ("91;101", "91;49"),  # L: bright red
    ("33;43", "33;49"),  # O: yellow
    ("32;42", "32;49"),  # S: green
    ("35;45", "35;49"),  # T: magenta
    ("31;41", "31;49"),  # Z: red
]
STANDARD_PIECES = [
    ("38;5;39;48;5;39", "38;5;39;49"),  # I: light blue
    ("38;5;25;48;5;25", "38;5;25;49"),  # J: dark blue
    ("38;5;208;48;5;208", "38;5;208;49"),  # L: orange
    ("38;5;220;48;5;220", "38;5;220;49"),  # O: yellow
    ("38;5;70;48;5;70", "38;5;70;49"),  # S: green
    ("38;5;90;48;5;90", "38;5;90;49"),  # T: purple
    ("38;5;160;48;5;160", "38;5;160;49"),  # Z: red
]


class Theme:
    """Escape sequences for one color theme.

    Border and flash keep the terminal's default colors, so that the game suits
    dark and light terminals alike.
    """

    def __init__(self, name: str) -> None:
        """Load the theme `name`: "system" (16 colors) or anything else for "standard" (256 colors)."""
        # Imre takes only straight-line assignments in an initializer.
        system = name == "system"
        pieces = SYSTEM_PIECES if system else STANDARD_PIECES
        self.score = sgr("32;49" if system else "38;5;70;49")
        self.help = sgr("33;49" if system else "38;5;220;49")
        self.hold = sgr("90;100" if system else "38;5;245;48;5;245")
        self.border = sgr("39;49")
        self.flash = sgr("39;49")
        self.empty = sgr("39;49")
        self.pieces = [sgr(cell) for cell, _ in pieces]
        self.ghosts = [sgr(ghost) for _, ghost in pieces]

    def piece(self, piece: int) -> str:
        """Return the color of a cell of `piece`; EMPTY gives the default colors."""
        if piece == EMPTY:
            return self.empty
        return self.pieces[THEME_ORDER[piece]]

    def ghost(self, piece: int) -> str:
        """Return the color of the ghost of `piece`; EMPTY gives the default colors."""
        if piece == EMPTY:
            return self.empty
        return self.ghosts[THEME_ORDER[piece]]

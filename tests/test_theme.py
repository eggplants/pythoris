"""Color themes."""

from __future__ import annotations

from pythoris.constants import EMPTY, I_PIECE, Z_PIECE
from pythoris.theme import Theme


def test_standard_theme_uses_256_colors() -> None:
    theme = Theme("standard")
    assert theme.piece(I_PIECE) == "\x1b[38;5;39;48;5;39m"
    assert theme.ghost(Z_PIECE) == "\x1b[38;5;160;49m"


def test_system_theme_uses_16_colors() -> None:
    theme = Theme("system")
    assert theme.piece(I_PIECE) == "\x1b[36;46m"
    assert theme.ghost(Z_PIECE) == "\x1b[31;49m"


def test_empty_cells_keep_the_default_colors() -> None:
    theme = Theme("system")
    assert theme.piece(EMPTY) == "\x1b[39;49m"
    assert theme.ghost(EMPTY) == "\x1b[39;49m"

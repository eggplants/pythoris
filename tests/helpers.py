"""Helpers for the tests that pytest and the Imre build of tests/native.py both run.

Imre compares neither lists nor optionals with `==`, so the tests compare lists
through their repr with `ints`.
"""

from __future__ import annotations

from pythoris.constants import BUFFER_ZONE_Y, EMPTY, NO_COMMAND, PLAYFIELD_W, Z_PIECE
from pythoris.game import Game, Options
from pythoris.keys import KeyDecoder
from pythoris.rng import Rng
from pythoris.terminal import Terminal


def ints(values: list[int]) -> str:
    """Return the repr of `values`, for comparing lists."""
    return f"{values}"


def fake_host() -> Terminal:
    """Return a host with a fake clock: sleeping only moves the clock."""
    return Terminal(KeyDecoder(), fake=True)


def new_game(seed: int, *, classic_rotation: bool = False) -> Game:
    """Return a game set up without drawing or waiting."""
    game = Game(Options(seed=seed, classic_rotation=classic_rotation), fake_host())
    game.setup()
    return game


def fill_row(game: Game, y: int, gaps: list[int]) -> None:
    """Fill row `y` but for the columns in `gaps`."""
    for x in range(PLAYFIELD_W):
        game.set_cell(x, y, EMPTY if x in gaps else Z_PIECE)


def field_empty(game: Game) -> bool:
    """Return whether the whole playfield, buffer zone included, is empty."""
    return all(game.cell(x, y) == EMPTY for y in range(BUFFER_ZONE_Y + 1) for x in range(PLAYFIELD_W))


def deal(seed: int, count: int) -> list[int]:
    """Return the first `count` pieces `seed` deals."""
    rng = Rng(seed)
    out: list[int] = []
    while len(out) < count:
        out.extend(rng.shuffle([1, 2, 3, 4, 5, 6, 7]))
    return out[:count]


def keys(decoder: KeyDecoder, text: str, *, capture: bool = True) -> list[int]:
    """Feed `text` to `decoder` and return the commands it gave."""
    out: list[int] = []
    for char in text:
        cmd = decoder.feed(char, capture=capture)
        if cmd != NO_COMMAND:
            out.append(cmd)
    return out

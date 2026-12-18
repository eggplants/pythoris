"""The controller loop of pythoris.cli, driven through a fake terminal's script."""

from __future__ import annotations

from helpers import fake_host

from pythoris.cli import play
from pythoris.constants import I_PIECE, START_X, START_Y
from pythoris.game import Game, Options


def test_closed_stdin_quits() -> None:
    host = fake_host()
    game = Game(Options(seed=1), host)
    play(game, host, host.keys)
    assert not game.running
    assert not game.gameover
    assert "Game Over!" in "".join(host.output)


def test_keys_move_and_drop_the_piece() -> None:
    host = fake_host()
    game = Game(Options(seed=1), host)
    host.script = ["\x1b[D", " ", "Q"]
    play(game, host, host.keys)
    # The I piece went one column left, then a hard drop locked it on the floor.
    assert (game.cell(2, 0), game.cell(5, 0), game.cell(6, 0)) == (I_PIECE, I_PIECE, 0)
    # It spawned on row 20 and fell 20 rows, at 2 points a row.
    assert game.score == 2 * 20
    assert host.keys.stopped
    assert not game.running


def test_timeouts_let_the_piece_fall() -> None:
    host = fake_host()
    game = Game(Options(seed=1), host)
    host.script = ["", "", ""]
    play(game, host, host.keys)
    assert game.current_y == START_Y - 3


def test_ctrl_c_aborts() -> None:
    host = fake_host()
    game = Game(Options(seed=1), host)
    host.script = ["x\x03x"]
    play(game, host, host.keys)
    assert host.interrupted
    assert game.running


def test_moves_are_ignored_while_paused() -> None:
    host = fake_host()
    game = Game(Options(seed=1), host)
    host.script = ["\t", "\x1b[D", "\t", "Q"]
    play(game, host, host.keys)
    assert not game.pause
    assert game.current_x == START_X
    assert not game.running

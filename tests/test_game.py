"""The rules, the scoring and the timers of the game."""

from __future__ import annotations

from helpers import fake_host, field_empty, fill_row, ints, new_game

from pythoris.constants import (
    ACTION_NONE,
    ACTION_QUAD,
    ACTION_SINGLE,
    BUFFER_ZONE_Y,
    EAST,
    HARD_DROP,
    HOLD,
    I_PIECE,
    L_PIECE,
    LEFT,
    LOCKDOWN_ALLOWED_MANIPULATIONS,
    LOCKDOWN_RULE_CLASSIC,
    LOCKDOWN_RULE_INFINITE,
    NORTH,
    O_PIECE,
    PAUSE,
    PLAYFIELD_H,
    QUIT,
    REFRESH_SCREEN,
    RIGHT,
    ROTATE_CCW,
    ROTATE_CW,
    S_PIECE,
    SOFT_DROP,
    SOUTH,
    START_Y,
    T_PIECE,
    TOGGLE_BEEP,
    TOGGLE_COLOR,
    TOGGLE_HELP,
    WEST,
    Z_PIECE,
)
from pythoris.game import Game, Options


def test_setup_fills_the_next_queue() -> None:
    game = new_game(1)
    assert ints(game.next_queue) == ints([2, 4, 6, 5, 3, 7, 1])
    assert game.level == 1
    assert game.goal == 5


def test_quad_perfect_clear() -> None:
    """A quad that leaves nothing: quad + perfect clear + hard drop."""
    game = new_game(1)
    for y in range(4):
        fill_row(game, y, [0])
    game.place_piece(I_PIECE, -2, 10, EAST)
    game.command(HARD_DROP)
    assert game.score == 800 + 2000 + 2 * 7
    assert game.lines_completed == 8
    assert game.level == 2
    assert game.perfect_clear
    assert field_empty(game)
    assert game.last_actions == "::Quad:"
    assert game.current_piece == I_PIECE


def test_tspin_double() -> None:
    """T-Spin Double into a T slot with an overhang at (3, 2)."""
    game = new_game(1)
    fill_row(game, 0, [4])
    fill_row(game, 1, [3, 4, 5])
    game.set_cell(3, 2, Z_PIECE)
    game.place_piece(T_PIECE, 3, 2, EAST)
    game.command(ROTATE_CW)
    assert game.current_rotation == SOUTH
    game.command(HARD_DROP)
    assert game.score == 1200
    assert game.last_actions == "::T-Spin: Double"
    assert game.lines_completed == 12
    assert game.cell(3, 0) == Z_PIECE
    assert not game.perfect_clear
    assert game.b2b_sequence_continues


def test_back_to_back_and_combo() -> None:
    game = new_game(1)
    game.update_score_on_completion(ACTION_QUAD)
    assert game.score == 800
    game.update_score_on_completion(ACTION_QUAD)
    # Back-to-Back quad with 1 REN at level 2
    assert game.score == 800 + 1600 + 800 + 100
    assert game.last_actions == "1 REN::Quad:::Back-to-Back"
    game.update_score_on_completion(ACTION_SINGLE)
    assert not game.b2b_sequence_continues
    assert game.combo_counter == 2
    game.update_score_on_completion(ACTION_NONE)
    assert game.combo_counter == -1
    assert game.last_actions == "::Single:"


def test_super_rotation_kicks_i_off_the_wall() -> None:
    game = new_game(1)
    game.place_piece(I_PIECE, -1, 10, WEST)
    game.command(ROTATE_CW)
    assert (game.current_rotation, game.current_x, game.current_y) == (NORTH, 0, 10)


def test_classic_rotation_does_not_kick() -> None:
    game = new_game(1, classic_rotation=True)
    game.place_piece(I_PIECE, -1, 10, WEST)
    game.command(ROTATE_CW)
    assert game.current_rotation == WEST


def test_extended_placement_locks_after_15_moves() -> None:
    game = new_game(1)
    game.place_piece(O_PIECE, 3, 1, NORTH)
    game.command(LEFT)
    assert game.lock_phase
    for i in range(1, LOCKDOWN_ALLOWED_MANIPULATIONS):
        game.command(RIGHT if i % 2 == 1 else LEFT)
    assert (game.cell(3, 0), game.cell(4, 0)) == (O_PIECE, O_PIECE)
    assert game.current_piece == I_PIECE


def test_timers_drop_and_lock_the_piece() -> None:
    """A piece falls once per FALL_SPEED and locks 0.5 s after landing."""
    host = fake_host()
    game = Game(Options(seed=1), host)
    game.start()
    assert game.current_piece == I_PIECE
    assert game.current_y == START_Y
    host.advance(1.0)
    game.run_timers(host.now())
    assert game.current_y == START_Y - 1
    game.command(SOFT_DROP)
    assert game.score == 1
    steps = 0
    while game.current_y > 1 and steps < 30:
        game.command(SOFT_DROP)
        steps += 1
    assert game.current_y == 1
    host.advance(0.6)
    game.run_timers(host.now())
    assert game.cell(3, 0) == I_PIECE
    assert game.current_piece == L_PIECE


def test_start_draws_the_countdown() -> None:
    host = fake_host()
    game = Game(Options(seed=1), host)
    game.start()
    screen = "".join(host.output)
    assert "READY" in screen
    assert "│SCORE:" in screen
    assert host.now() == 4.0


def test_block_out_is_game_over() -> None:
    """A new piece that does not fit ends the game."""
    game = new_game(1)
    for y in range(BUFFER_ZONE_Y + 1):
        fill_row(game, y, [0])
    game.get_next()
    assert (game.gameover, game.running) == (True, False)


def test_lock_out_is_game_over() -> None:
    """A piece that locks wholly above the visible playfield ends the game."""
    game = new_game(1)
    for y in range(PLAYFIELD_H):
        fill_row(game, y, [0])
    game.place_piece(O_PIECE, 3, PLAYFIELD_H + 1, NORTH)
    game.command(HARD_DROP)
    assert (game.gameover, game.running) == (True, False)


def test_hold_swaps_once_per_piece() -> None:
    game = new_game(1)
    game.get_next()
    assert game.current_piece == I_PIECE
    game.command(HOLD)
    assert (game.hold_queue, game.current_piece) == (I_PIECE, L_PIECE)
    game.command(HOLD)
    assert (game.hold_queue, game.current_piece) == (I_PIECE, L_PIECE)
    game.command(HARD_DROP)
    game.command(HOLD)
    assert game.hold_queue == S_PIECE
    assert game.current_piece == I_PIECE


def test_pause_stops_the_timers() -> None:
    host = fake_host()
    game = Game(Options(seed=1), host)
    game.start()
    game.command(PAUSE)
    assert game.pause
    assert game.next_deadline() == -1.0
    game.command(LEFT)
    assert game.current_x == 3
    host.advance(10.0)
    game.command(PAUSE)
    assert not game.pause
    # Resuming counts down 4 s, then the piece falls after the second it had left.
    assert game.next_deadline() == host.now() + 1.0
    assert "PAUSE" in "".join(host.output) + game.take_output()


def test_toggles() -> None:
    game = new_game(1)
    game.take_output()
    game.command(TOGGLE_HELP)
    assert not game.help_on
    assert "Move Left" not in game.take_output()
    game.command(TOGGLE_BEEP)
    assert not game.beep_on
    assert "\x07" not in game.take_output()
    game.command(TOGGLE_BEEP)
    assert "\x07" in game.take_output()
    game.command(TOGGLE_COLOR)
    assert game.no_color
    assert "\x1b[38;5;" not in game.take_output()
    game.command(REFRESH_SCREEN)
    assert "\x1b[H\x1b[2J" in game.take_output()


def test_rotate_ccw() -> None:
    game = new_game(1)
    game.place_piece(T_PIECE, 3, 10, NORTH)
    game.command(ROTATE_CCW)
    assert game.current_rotation == WEST


def test_infinite_placement_never_locks_on_moves() -> None:
    host = fake_host()
    game = Game(Options(seed=1, lockdown_rule=LOCKDOWN_RULE_INFINITE), host)
    game.setup()
    game.place_piece(O_PIECE, 3, 1, NORTH)
    game.command(LEFT)
    for i in range(LOCKDOWN_ALLOWED_MANIPULATIONS * 2):
        host.advance(0.4)
        game.run_timers(host.now())
        game.command(RIGHT if i % 2 == 0 else LEFT)
    assert game.current_piece == O_PIECE
    host.advance(0.6)
    game.run_timers(host.now())
    assert game.current_piece == I_PIECE


def test_classic_lockdown_keeps_the_timer_running() -> None:
    host = fake_host()
    game = Game(Options(seed=1, lockdown_rule=LOCKDOWN_RULE_CLASSIC), host)
    game.setup()
    game.place_piece(O_PIECE, 3, 1, NORTH)
    game.command(LEFT)
    host.advance(0.3)
    game.command(RIGHT)
    host.advance(0.3)
    game.run_timers(host.now())
    assert game.current_piece == I_PIECE


def test_quit_command_ends_the_game() -> None:
    game = new_game(1)
    game.command(QUIT)
    assert (game.gameover, game.running) == (False, False)

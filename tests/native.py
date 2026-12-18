"""Run the shared tests without pytest, so that Imre can compile them.

`mise run test-native` builds this file with Imre, runs it next to CPython and
compares the two outputs. Imre has no reflection to discover the tests, so
each one is listed here; tests/test_native.py checks that none is missing.

The output also carries a digest of everything a long scripted game draws, so
the comparison covers the screen bytes as well as the assertions.
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

import test_game
import test_keys
import test_play
import test_rng
import test_theme
from helpers import fake_host

from pythoris.constants import (
    EMPTY,
    HARD_DROP,
    HOLD,
    LEFT,
    PAUSE,
    PLAYFIELD_W,
    REFRESH_SCREEN,
    RIGHT,
    ROTATE_CCW,
    ROTATE_CW,
    SOFT_DROP,
    TOGGLE_COLOR,
    TOGGLE_HELP,
)
from pythoris.game import Game, Options

if TYPE_CHECKING:
    from collections.abc import Callable


class Runner:
    """Counts and reports the tests in TAP style."""

    def __init__(self) -> None:
        """Start with no tests run."""
        self.count = 0
        self.failures = 0

    def run(self, name: str, test: Callable[[], None]) -> None:
        """Run one test and print its result."""
        self.count += 1
        try:
            test()
        except AssertionError as error:
            self.failures += 1
            print(f"not ok {self.count} - {name}: {error}")
            return
        print(f"ok {self.count} - {name}")


class Lcg:
    """A small deterministic generator for the scripted game."""

    def __init__(self) -> None:
        """Start from a fixed state."""
        self.state = 12345

    def next(self, bound: int) -> int:
        """Return a number in 0..bound-1."""
        self.state = (self.state * 1103515245 + 12345) & 0x7FFFFFFF
        return (self.state >> 8) % bound


def transcript() -> str:
    """Play scripted games with garbage rows and return a digest of everything they drew."""
    moves = [LEFT, RIGHT, ROTATE_CW, ROTATE_CCW, SOFT_DROP, HARD_DROP, HOLD, SOFT_DROP, HARD_DROP]
    toggles = [PAUSE, TOGGLE_COLOR, TOGGLE_HELP, REFRESH_SCREEN]
    steps = [0.0, 0.05, 0.3, 0.6, 1.0]
    lcg = Lcg()
    screen = ""
    seed = 1
    for _ in range(12):
        host = fake_host()
        game = Game(Options(seed=seed, theme="system" if seed % 2 == 0 else "standard"), host)
        game.start()
        gap = lcg.next(PLAYFIELD_W)
        for y in range(lcg.next(12)):
            if lcg.next(4) == 0:
                gap = lcg.next(PLAYFIELD_W)
            for x in range(PLAYFIELD_W):
                game.set_cell(x, y, EMPTY if x == gap else 1 + lcg.next(7))
        while game.running:
            host.advance(steps[lcg.next(len(steps))])
            game.run_timers(host.now())
            cmd = toggles[lcg.next(len(toggles))] if lcg.next(50) == 0 else moves[lcg.next(len(moves))]
            if game.running:
                game.command(cmd)
            game.flush_screen()
        screen += "".join(host.output)
        seed += 1
    digest = 0
    for char in screen:
        digest = (digest * 31 + ord(char)) & 0xFFFFFFFF
    return f"# transcript: {len(screen)} characters, digest {digest:08x}"


def main() -> int:
    """Run every shared test; return the exit status."""
    r = Runner()
    r.run("test_rng.test_seed_1_deals_as_shtris", test_rng.test_seed_1_deals_as_shtris)
    r.run("test_rng.test_seed_12345_deals_as_shtris", test_rng.test_seed_12345_deals_as_shtris)
    r.run("test_rng.test_seed_4294967295_deals_as_shtris", test_rng.test_seed_4294967295_deals_as_shtris)
    r.run("test_rng.test_state_stays_32_bit", test_rng.test_state_stays_32_bit)
    r.run("test_rng.test_random_seed_is_in_range", test_rng.test_random_seed_is_in_range)

    r.run("test_keys.test_arrow_keys", test_keys.test_arrow_keys)
    r.run("test_keys.test_letter_keys", test_keys.test_letter_keys)
    r.run("test_keys.test_numpad", test_keys.test_numpad)
    r.run("test_keys.test_modified_arrows_are_ignored", test_keys.test_modified_arrows_are_ignored)
    r.run("test_keys.test_f1_pauses", test_keys.test_f1_pauses)
    r.run("test_keys.test_upper_case_toggles", test_keys.test_upper_case_toggles)
    r.run("test_keys.test_released_input_drops_keys", test_keys.test_released_input_drops_keys)
    r.run("test_keys.test_ctrl_c_aborts_even_when_released", test_keys.test_ctrl_c_aborts_even_when_released)
    r.run("test_keys.test_esc_esc_quits_then_the_decoder_stops", test_keys.test_esc_esc_quits_then_the_decoder_stops)
    r.run("test_keys.test_q_quits", test_keys.test_q_quits)

    r.run("test_theme.test_standard_theme_uses_256_colors", test_theme.test_standard_theme_uses_256_colors)
    r.run("test_theme.test_system_theme_uses_16_colors", test_theme.test_system_theme_uses_16_colors)
    r.run("test_theme.test_empty_cells_keep_the_default_colors", test_theme.test_empty_cells_keep_the_default_colors)

    r.run("test_game.test_setup_fills_the_next_queue", test_game.test_setup_fills_the_next_queue)
    r.run("test_game.test_quad_perfect_clear", test_game.test_quad_perfect_clear)
    r.run("test_game.test_tspin_double", test_game.test_tspin_double)
    r.run("test_game.test_back_to_back_and_combo", test_game.test_back_to_back_and_combo)
    r.run("test_game.test_super_rotation_kicks_i_off_the_wall", test_game.test_super_rotation_kicks_i_off_the_wall)
    r.run("test_game.test_classic_rotation_does_not_kick", test_game.test_classic_rotation_does_not_kick)
    r.run(
        "test_game.test_extended_placement_locks_after_15_moves",
        test_game.test_extended_placement_locks_after_15_moves,
    )
    r.run("test_game.test_timers_drop_and_lock_the_piece", test_game.test_timers_drop_and_lock_the_piece)
    r.run("test_game.test_start_draws_the_countdown", test_game.test_start_draws_the_countdown)
    r.run("test_game.test_block_out_is_game_over", test_game.test_block_out_is_game_over)
    r.run("test_game.test_lock_out_is_game_over", test_game.test_lock_out_is_game_over)
    r.run("test_game.test_hold_swaps_once_per_piece", test_game.test_hold_swaps_once_per_piece)
    r.run("test_game.test_pause_stops_the_timers", test_game.test_pause_stops_the_timers)
    r.run("test_game.test_toggles", test_game.test_toggles)
    r.run("test_game.test_rotate_ccw", test_game.test_rotate_ccw)
    r.run(
        "test_game.test_infinite_placement_never_locks_on_moves",
        test_game.test_infinite_placement_never_locks_on_moves,
    )
    r.run(
        "test_game.test_classic_lockdown_keeps_the_timer_running",
        test_game.test_classic_lockdown_keeps_the_timer_running,
    )
    r.run("test_game.test_quit_command_ends_the_game", test_game.test_quit_command_ends_the_game)

    r.run("test_play.test_closed_stdin_quits", test_play.test_closed_stdin_quits)
    r.run("test_play.test_keys_move_and_drop_the_piece", test_play.test_keys_move_and_drop_the_piece)
    r.run("test_play.test_timeouts_let_the_piece_fall", test_play.test_timeouts_let_the_piece_fall)
    r.run("test_play.test_ctrl_c_aborts", test_play.test_ctrl_c_aborts)
    r.run("test_play.test_moves_are_ignored_while_paused", test_play.test_moves_are_ignored_while_paused)

    print(transcript())
    print(f"{r.count} tests, {r.failures} failures")
    return 0 if r.failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

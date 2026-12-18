"""Decoding keys into commands."""

from __future__ import annotations

from helpers import ints, keys

from pythoris.constants import (
    ABORT,
    HARD_DROP,
    HOLD,
    LEFT,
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
from pythoris.keys import KeyDecoder


def test_arrow_keys() -> None:
    assert ints(keys(KeyDecoder(), "\x1b[A\x1b[B\x1b[C\x1b[D")) == ints([ROTATE_CW, SOFT_DROP, RIGHT, LEFT])


def test_letter_keys() -> None:
    assert ints(keys(KeyDecoder(), "xzc \t")) == ints([ROTATE_CW, ROTATE_CCW, HOLD, HARD_DROP, PAUSE])


def test_numpad() -> None:
    expected = [HOLD, ROTATE_CW, SOFT_DROP, ROTATE_CCW, LEFT, ROTATE_CW, RIGHT, ROTATE_CCW, HARD_DROP, ROTATE_CW]
    assert ints(keys(KeyDecoder(), "0123456789")) == ints(expected)


def test_modified_arrows_are_ignored() -> None:
    assert ints(keys(KeyDecoder(), "\x1b[1;5A\x1b[1;2D")) == ints([])


def test_f1_pauses() -> None:
    assert ints(keys(KeyDecoder(), "\x1bOP")) == ints([PAUSE])


def test_upper_case_toggles() -> None:
    expected = [REFRESH_SCREEN, TOGGLE_COLOR, TOGGLE_BEEP, TOGGLE_HELP]
    assert ints(keys(KeyDecoder(), "RCBH")) == ints(expected)


def test_released_input_drops_keys() -> None:
    assert ints(keys(KeyDecoder(), "xz", capture=False)) == ints([])


def test_ctrl_c_aborts_even_when_released() -> None:
    assert ints(keys(KeyDecoder(), "\x03", capture=False)) == ints([ABORT])


def test_esc_esc_quits_then_the_decoder_stops() -> None:
    decoder = KeyDecoder()
    assert ints(keys(decoder, "\x1b\x1bxz")) == ints([QUIT])
    assert decoder.stopped
    assert ints(keys(decoder, "\x03")) == ints([ABORT])


def test_q_quits() -> None:
    assert ints(keys(KeyDecoder(), "Qx")) == ints([QUIT])

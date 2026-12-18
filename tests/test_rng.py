"""The piece order. The expected values come from shtris's own shuffle."""

from __future__ import annotations

from helpers import deal, ints

from pythoris.rng import MASK32, Rng, random_seed


def test_seed_1_deals_as_shtris() -> None:
    assert ints(deal(1, 21)) == ints([2, 4, 6, 5, 3, 7, 1, 1, 2, 7, 3, 4, 6, 5, 7, 3, 2, 5, 1, 4, 6])


def test_seed_12345_deals_as_shtris() -> None:
    assert ints(deal(12345, 21)) == ints([4, 1, 7, 5, 3, 6, 2, 2, 5, 1, 3, 4, 7, 6, 7, 4, 6, 1, 2, 3, 5])


def test_seed_4294967295_deals_as_shtris() -> None:
    assert ints(deal(4294967295, 21)) == ints([3, 2, 6, 4, 1, 5, 7, 3, 2, 5, 4, 1, 6, 7, 3, 1, 2, 5, 7, 4, 6])


def test_state_stays_32_bit() -> None:
    rng = Rng(MASK32)
    for _ in range(100):
        assert 0 < rng.next_value() <= MASK32


def test_random_seed_is_in_range() -> None:
    assert 1 <= random_seed() <= MASK32

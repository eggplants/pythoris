"""The piece randomizer: xorshift32 and the shuffle of shtris."""

from __future__ import annotations

import time

MASK32 = 0xFFFFFFFF
SEED_BYTES = 4


class Rng:
    """xorshift32 and the "rotate, then pick the head" shuffle of shtris.

    `--seed N` deals the same pieces as `shtris --seed N`.
    """

    def __init__(self, seed: int) -> None:
        """Start the generator at `seed`, which must not be 0."""
        self.state = seed

    def next_value(self) -> int:
        """Advance the generator and return its new state."""
        v = self.state
        v ^= (v << 13) & MASK32
        v ^= (v >> 17) & 0x1FFFF
        v ^= (v << 5) & MASK32
        self.state = v
        return v

    def shuffle(self, items: list[int]) -> list[int]:
        """Shuffle a copy of `items` as shtris writes Fisher-Yates.

        It rotates the list left by a random amount, then takes its head.
        """
        rest = list(items)
        shuffled: list[int] = []
        while len(rest) > 1:
            shift = self.next_value() % len(rest)
            shuffled.append(rest[shift])
            rest = rest[shift + 1 :] + rest[:shift]
        shuffled.append(rest[0])
        return shuffled


def random_seed() -> int:
    """Return a seed in 1..4294967295 from /dev/urandom, or the clock without it."""
    seed = 0
    try:
        with open("/dev/urandom", "rb") as f:  # noqa: PTH123 -- Imre has no Path.read_bytes with a size
            data = f.read(SEED_BYTES)
            if len(data) == SEED_BYTES:
                seed = int.from_bytes(data, "little")
    except OSError:
        seed = 0
    if seed == 0:
        seed = int(time.time()) & MASK32
    if seed == 0:
        seed = 1
    return seed

"""Play pythoris on a pseudo-terminal, as a player would, and check how it leaves the terminal.

CPython only: it needs `pty`. test_terminal.py runs the scenarios on CPython, and
`mise run test-native` runs them on the native build:

    python tests/pty_drive.py ./build/pythoris
"""

from __future__ import annotations

import os
import pty
import select
import shlex
import signal
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

# Each scenario times its keys from the first time the game shows a given text,
# not from the start, so that a slow start (a container's, say) moves nothing.
# The game drops keys typed during its countdown and takes them once it draws
# the first piece and its ghost; READY shows once the terminal is in raw mode.
# The last key repeats until the game exits, in case the runner is slow.
GHOST = "░░".encode()
READY = b"READY"
REPEAT = 0.5

# PENDIN, "retype pending input", in the lflag of the `stty -g` that macOS prints
# (`gfmt1:...:lflag=<hex>:...`). XNU's <sys/termios.h> marks it as state, not a
# setting: the kernel sets it whenever a tcsetattr that does not flush input turns
# ICANON back on, as `stty <saved>` does, ORs it into every later tcsetattr, and
# clears it only when something next reads the terminal. A game that restored every
# setting still leaves it set, so the comparison ignores this one bit.
PENDIN_GFMT1 = 0x20000000


@dataclass
class Result:
    """What one game left behind."""

    status: int
    screen: str
    stty_before: str
    stty_after: str


@dataclass
class Scenario:
    """Keys to type at given seconds, and what the game must show and exit with.

    The seconds count from the first time the game shows `cue`.
    """

    name: str
    args: list[str]
    keys: list[tuple[float, bytes]]
    status: int
    shows: list[str]
    cue: bytes = GHOST


SCENARIOS = [
    Scenario(
        "quit",
        ["--seed", "1"],
        [
            (0.1, b"\x1b[D"),  # left
            (0.2, b"x"),  # rotate
            (0.3, b"c"),  # hold
            (0.4, b" "),  # hard drop
            (0.5, b"\t"),  # pause
            (0.6, b"\t"),  # resume, after another countdown
            (5.1, b"Q"),
        ],
        0,
        ["READY", "PAUSE", "Game Over!", "> Quit"],
    ),
    Scenario(
        "ctrl-c during the countdown",
        ["--seed", "1"],
        [(1.0, b"\x03")],
        130,
        ["READY", "> Abort"],
        cue=READY,
    ),
    Scenario(
        "game over",
        ["--seed", "1", "--level", "15", "--no-beep"],
        [(0.1 + i * 0.1, b" ") for i in range(40)] + [(6.0, b"\r")],
        0,
        ["Game Over!", "Press enter to continue", "> Quit"],
    ),
]


def drive(command: list[str], keys: list[tuple[float, bytes]], *, cue: bytes, timeout: float = 30.0) -> Result:
    """Run `command` on a pty, type `keys`, and return what it showed and left behind."""
    with tempfile.TemporaryDirectory() as tmp:
        before, after, status = Path(tmp, "before"), Path(tmp, "after"), Path(tmp, "status")
        script = f"stty -g > {before}; {shlex.join(command)}; echo $? > {status}; stty -g > {after}"
        pid, fd = pty.fork()
        if pid == 0:  # pragma: no cover -- the child becomes the shell
            os.execvp("sh", ["sh", "-c", script])  # noqa: S606, S607 -- a fixed script for sh from PATH
        screen = bytearray()
        start = time.monotonic()
        anchor = None
        pending = list(keys)
        last = keys[-1][1]
        next_repeat = keys[-1][0] + REPEAT
        try:
            while (now := time.monotonic()) - start < timeout:
                if anchor is None and cue in screen:
                    anchor = now
                elapsed = -1.0 if anchor is None else now - anchor
                while pending and 0 <= pending[0][0] <= elapsed:
                    os.write(fd, pending.pop(0)[1])
                if not pending and elapsed >= next_repeat:
                    os.write(fd, last)
                    next_repeat += REPEAT
                if select.select([fd], [], [], 0.05)[0]:
                    try:
                        data = os.read(fd, 65536)
                    except OSError:  # EIO on Linux once the shell exits
                        break
                    if not data:
                        break
                    screen += data
            else:
                os.kill(pid, signal.SIGKILL)
        finally:
            os.close(fd)
            os.waitpid(pid, 0)
        return Result(
            status=int(status.read_text()) if status.exists() else -1,
            screen=screen.decode(errors="replace"),
            stty_before=before.read_text(),
            stty_after=after.read_text() if after.exists() else "",
        )


def settings(stty_g: str) -> str:
    """Return what `stty -g` printed without the state bit PENDIN that macOS's kernel sets on its own.

    Linux's format has no named fields and passes through unchanged.
    """

    def without_pendin(field: str) -> str:
        name, _, value = field.partition("=")
        return f"lflag={int(value, 16) & ~PENDIN_GFMT1:x}" if name == "lflag" else field

    fields = stty_g.strip().split(":")
    if fields[0] != "gfmt1":
        return stty_g
    return ":".join(without_pendin(field) for field in fields)


def problems(command: list[str], scenario: Scenario) -> list[str]:
    """Play `scenario` with `command` and return what went wrong."""
    result = drive([*command, *scenario.args], scenario.keys, cue=scenario.cue)
    found = [f"exit status {result.status}, not {scenario.status}"] if result.status != scenario.status else []
    found += [f"never showed {text!r}" for text in scenario.shows if text not in result.screen]
    if settings(result.stty_after) != settings(result.stty_before):
        found.append(f"left the terminal as {result.stty_after!r}, not {result.stty_before!r}")
    return found


def main(command: list[str]) -> int:
    """Play every scenario with `command`; return the exit status."""
    failed = False
    for scenario in SCENARIOS:
        found = problems(command, scenario)
        failed = failed or bool(found)
        print(f"{'not ok' if found else 'ok'} - {scenario.name}{': ' if found else ''}{'; '.join(found)}")  # noqa: T201
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

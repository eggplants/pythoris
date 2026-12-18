"""The host of the game: the terminal, the clock and the debug log."""

from __future__ import annotations

import os
import select
import subprocess
import sys
import time
from typing import TYPE_CHECKING

from .constants import ABORT, CTRL_C, ERRLOG_Y, ESC, EXIT_ROW

if TYPE_CHECKING:
    from .keys import KeyDecoder

LOG = ".log"
STDIN = 0
READ_SIZE = 256


def read_available() -> str | None:
    """Read the bytes waiting on stdin, without blocking.

    Each byte becomes the character with the same code point. Returns None
    once stdin is closed and nothing was read.
    """
    out = ""
    while select.select([STDIN], [], [], 0.0)[0]:
        chunk = os.read(STDIN, READ_SIZE)
        if not chunk:
            if not out:
                return None
            break
        out += "".join(chr(b) for b in chunk)
        if len(chunk) < READ_SIZE:
            break
    return out


def stty(*args: str) -> bool:
    """Run stty on the terminal of stdin; return whether it succeeded."""
    try:
        result = subprocess.run(["stty", *args], stderr=subprocess.DEVNULL, check=False)
    except OSError:
        return False
    return result.returncode == 0


def stty_settings() -> str:
    """Return the settings `stty -g` prints, or "" without a terminal or stty."""
    try:
        result = subprocess.run(["stty", "-g"], capture_output=True, text=True, check=False)
    except OSError:
        return ""
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


class Terminal:
    """The real host for Game, or with `fake` a stand-in with a fake clock for the tests.

    Imre calls methods on an object's exact class, so the stand-in cannot be a
    subclass that Game sees through this type: it is a mode of this class. A
    fake terminal writes to `output`, sleeping only moves its clock, and each
    wait_input returns the next chunk of `script` ("" waits out the timeout),
    then None as if stdin had closed.

    Imre has no termios, so the terminal mode goes through stty, as it does on
    CPython.
    """

    def __init__(self, keys: KeyDecoder, *, fake: bool = False) -> None:
        """Make a host that hands bytes typed during a sleep to `keys`."""
        self.keys = keys
        self.fake = fake
        self.clock = 0.0
        self.output: list[str] = []
        self.script: list[str] = []
        self.saved_stty = ""
        self.interrupted = False
        self.pending = ""

    def interrupt(self) -> None:
        """Record a Ctrl-C."""
        self.interrupted = True

    def now(self) -> float:
        """Return the time in seconds.

        Imre has only the wall clock, so a step back holds the clock still.
        """
        if self.fake:
            return self.clock
        t = time.time()
        if t < self.clock:
            return self.clock
        self.clock = t
        return t

    def advance(self, seconds: float) -> None:
        """Move the fake clock forward."""
        self.clock += seconds

    def sleep(self, seconds: float) -> None:
        """Sleep, but return early on Ctrl-C.

        Other keys typed meanwhile are kept for the next wait_input.
        """
        if self.fake:
            self.clock += seconds
            return
        deadline = self.now() + seconds
        while not self.interrupted:
            left = deadline - self.now()
            if left <= 0:
                break
            if not select.select([STDIN], [], [], left)[0]:
                continue
            data = read_available()
            if data is None:
                break
            self.pending = self.pending + data  # Imre: no += on a str field
            if CTRL_C in data:
                self.interrupted = True

    def write(self, text: str) -> None:
        """Write `text` to the screen at once."""
        if self.fake:
            self.output.append(text)
            return
        sys.stdout.write(text)
        sys.stdout.flush()

    def log(self, message: str) -> None:
        """Append a line to the debug log."""
        if self.fake:
            return
        try:
            with open(LOG, "a", encoding="utf-8") as f:  # noqa: PTH123 -- Imre has no Path.open
                f.write(message + "\n")
        except OSError:
            return

    def discard_input(self) -> None:
        """Drop the keys typed while input was released, as shtris's reader does.

        Ctrl-C still counts.
        """
        if self.fake:
            return
        data = self.pending
        self.pending = ""
        more = read_available()
        if more is not None:
            data += more
        for char in data:
            if self.keys.feed(char, capture=False) == ABORT:
                self.interrupted = True

    def wait_input(self, timeout: float) -> str | None:
        """Wait up to `timeout` seconds for key bytes.

        Returns "" on timeout and None once stdin is closed.
        """
        if self.pending:
            data = self.pending
            self.pending = ""
            return data
        if timeout < 0:
            timeout = 0.0
        if self.fake:
            if not self.script:
                return None
            data = self.script[0]
            self.script = self.script[1:]
            if not data:
                self.clock += timeout
            return data
        if not select.select([STDIN], [], [], timeout)[0]:
            return ""
        return read_available()

    def enter(self) -> None:
        """Hide the cursor, clear the screen and switch the terminal to raw mode."""
        self.saved_stty = stty_settings()
        self.write(f"{ESC}[?25l")  # hide cursor
        self.write(f"{ESC}[2J")  # clear screen
        self.write(f"{ESC}[{ERRLOG_Y}H{ESC}7")  # save a cursor position below the game
        # No echo, no line buffering, no flow control; Ctrl-C arrives as a byte.
        stty("-echo", "-icanon", "-ixon", "-isig", "time", "0", "min", "1")

    def leave(self, message: str) -> None:
        """Restore the terminal and show `message` below the game."""
        if self.saved_stty:
            stty(self.saved_stty)
        self.saved_stty = ""
        self.write(exit_line(message))
        self.write(f"{ESC}8")  # restore cursor position
        self.write(f"{ESC}[?25h")  # show cursor

    def wait_enter(self) -> None:
        """After a game over, wait for Enter, so keys typed in a hurry do not spill into the shell."""
        self.write(exit_line("Press enter to continue ..."))
        while True:
            data = self.wait_input(1.0)
            if data is None:
                return
            for char in data:
                if char in "\n\r":
                    return
                if char == CTRL_C:
                    self.interrupted = True
                    return


def exit_line(message: str) -> str:
    """Return the sequence that shows `message` on the row below the game."""
    return f"{ESC}[{EXIT_ROW};1H{ESC}[K> {message}\n"

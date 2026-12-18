"""The real terminal: raw mode, keys, the exit status and the restored settings.

Each scenario plays a game on a pseudo-terminal, so these tests take seconds.
"""

from __future__ import annotations

import sys

import pytest
from pty_drive import SCENARIOS, Scenario, problems, settings

from pythoris.terminal import exit_line


def test_exit_line_goes_below_the_game():
    assert exit_line("Quit") == "\x1b[23;1H\x1b[K> Quit\n"


# What `stty -g` printed before and after a game on macOS's pty in CI.
GFMT1_CC = (
    "discard=f:dsusp=19:eof=4:eol=ff:eol2=ff:erase=7f:intr=3:kill=15:lnext=16:min=1:quit=1c:reprint=12:"
    "start=11:status=14:stop=13:susp=1a:time=0:werase=17:ispeed=9600:ospeed=9600\n"
)
GFMT1_BEFORE = f"gfmt1:cflag=4b00:iflag=2b02:lflag=5cb:oflag=3:{GFMT1_CC}"
GFMT1_PENDIN = f"gfmt1:cflag=4b00:iflag=2b02:lflag=200005cb:oflag=3:{GFMT1_CC}"
GFMT1_RAW = f"gfmt1:cflag=4b00:iflag=2b02:lflag=4c3:oflag=3:{GFMT1_CC}"  # -icanon -echo


def test_settings_ignore_the_pendin_state_of_macos():
    assert settings(GFMT1_PENDIN) == settings(GFMT1_BEFORE)


def test_settings_keep_the_other_lflag_bits_of_macos():
    assert settings(GFMT1_RAW) != settings(GFMT1_BEFORE)
    assert settings(GFMT1_PENDIN.replace("lflag=200005cb", "lflag=200004c3")) != settings(GFMT1_BEFORE)


def test_settings_leave_linux_as_it_is():
    linux = "500:5:bf:8a3b:3:1c:7f:15:4:0:1:0:11:13:1a:0:12:f:17:16:0:0:0:0:0:0:0:0:0:0:0:0:0:0:0:0\n"
    assert settings(linux) == linux


@pytest.mark.skipif(sys.platform == "win32", reason="needs a pty")
@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda scenario: scenario.name)
def test_scenario_on_cpython(scenario: Scenario):
    assert problems([sys.executable, "-m", "pythoris"], scenario) == []

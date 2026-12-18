"""The real terminal: raw mode, keys, the exit status and the restored settings.

Each scenario plays a game on a pseudo-terminal, so these tests take seconds.
"""

from __future__ import annotations

import sys

import pytest
from pty_drive import SCENARIOS, Scenario, problems

from pythoris.terminal import exit_line


def test_exit_line_goes_below_the_game():
    assert exit_line("Quit") == "\x1b[23;1H\x1b[K> Quit\n"


@pytest.mark.skipif(sys.platform == "win32", reason="needs a pty")
@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda scenario: scenario.name)
def test_scenario_on_cpython(scenario: Scenario):
    assert problems([sys.executable, "-m", "pythoris"], scenario) == []

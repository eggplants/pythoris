"""The command line. These tests use pytest's fixtures, so only CPython runs them.

`mise run test-native` compares the native build's command line with CPython's.
"""

from __future__ import annotations

import re

import pytest

from pythoris import __version__
from pythoris.cli import integer_arg, main, parse, usage
from pythoris.constants import LOCKDOWN_RULE_CLASSIC, LOCKDOWN_RULE_EXTENDED, LOCKDOWN_RULE_INFINITE
from pythoris.game import Options


def test_version_is_semver():
    # release.yml compares it with the tag
    assert re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", __version__)


def test_help_prints_the_usage(capsys):
    assert main(["--help"]) == 0
    assert capsys.readouterr().out == usage()


def test_version_flag_prints_the_version(capsys):
    assert main(["-V"]) == 0
    assert capsys.readouterr().out == f"{__version__}\n"


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--level", "0"], "invalid level '0'"),
        (["--level", "16"], "invalid level '16'"),
        (["--level", "1_0"], "invalid level '1_0'"),
        (["--level", " 5"], "invalid level ' 5'"),
        (["-l"], "option '-l' requires an argument"),
        (["--seed", "0"], "invalid seed '0'"),
        (["--seed", "4294967296"], "invalid seed '4294967296'"),
        (["--rotation", "x"], "unrecognized rotation mode 'x'"),
        (["--lockdown", "x"], "unrecognized lockdown rule 'x'"),
        (["--theme", "x"], "unrecognized color theme 'x'"),
        (["--bogus"], "unrecognized option '--bogus'"),
    ],
)
def test_bad_arguments_print_the_usage(capsys, args, message):
    assert main(args) == 1
    err = capsys.readouterr().err
    assert err == f"pythoris: {message}\n{usage()}"


def test_parse_sets_every_option():
    options = Options()
    args = [
        "-d",
        "--level",
        "15",
        "--rotation",
        "classic",
        "--lockdown",
        "infinite",
        "--seed",
        "4294967295",
        "--theme",
        "system",
        "--no-beep",
        "--no-color",
        "--hide-help",
    ]
    assert parse(args, options) is None
    assert options == Options(
        starting_level=15,
        classic_rotation=True,
        lockdown_rule=LOCKDOWN_RULE_INFINITE,
        seed=4294967295,
        theme="system",
        beep=False,
        color=False,
        help=False,
        debug=True,
    )


@pytest.mark.parametrize(
    ("value", "rule"),
    [("extended", LOCKDOWN_RULE_EXTENDED), ("infinite", LOCKDOWN_RULE_INFINITE), ("classic", LOCKDOWN_RULE_CLASSIC)],
)
def test_lockdown_rules(value, rule):
    options = Options()
    assert parse(["--lockdown", value], options) is None
    assert options.lockdown_rule == rule


def test_needs_an_interactive_terminal(capsys, monkeypatch):
    monkeypatch.setattr("pythoris.cli.os.isatty", lambda _fd: False)
    assert main([]) == 1
    assert capsys.readouterr().err == "pythoris: needs an interactive terminal\n"


@pytest.mark.parametrize(
    ("text", "expected"),
    [("1", True), ("-12", True), ("", False), ("-", False), ("1_0", False), (" 1", False), ("\u0661", False)],
)
def test_integer_arg(text, expected):
    assert integer_arg(text) is expected

"""Command line entry point for pythoris."""

from __future__ import annotations

import os
import sys

from . import __version__
from .constants import (
    ABORT,
    LEVEL_MAX,
    LOCKDOWN_RULE_CLASSIC,
    LOCKDOWN_RULE_EXTENDED,
    LOCKDOWN_RULE_INFINITE,
    NO_COMMAND,
    QUIT,
)
from .game import Game, Options
from .keys import KeyDecoder
from .rng import MASK32
from .terminal import Terminal

PROG = "pythoris"
STATUS_INTERRUPTED = 130


def usage() -> str:
    """Return the help text."""
    return f"""
Usage: {PROG} [options]

Options:
 -d, --debug          debug mode (appends to ./.log)
 -l, --level <LEVEL>  game level (default=1). range from 1 to {LEVEL_MAX}
 --rotation <MODE>    use 'Super' or 'Classic' rotation system
                      MODE can be 'super'(default) or 'classic'
 --lockdown <RULE>    Three rulesets -Infinite Placement, Extended, and Classic-
                      dictate the conditions for Lock Down.
                      RULE can be 'extended'(default), 'infinite', 'classic'
 --seed <SEED>        random seed to determine the order of pieces.
                      range from 1 to 4294967295.
 --theme <THEME>      color theme 'standard'(default), 'system'
 --no-color           don't display colors
 --no-beep            disable beep
 --hide-help          don't show help on start

 -h, --help     display this help and exit
 -V, --version  output version information and exit

Version:
 {__version__}

"""


def integer_arg(text: str) -> bool:
    """Return whether `text` is a decimal integer in ASCII digits, with an optional minus sign.

    `int()` alone also takes underscores and surrounding spaces.
    """
    digits = text[1:] if text.startswith("-") else text  # noqa: FURB188 -- Imre has no str.removeprefix
    return digits != "" and all(c in "0123456789" for c in digits)


def die_usage(message: str) -> int:
    """Print `message` and the help to stderr; return the exit status."""
    sys.stderr.write(f"{PROG}: {message}\n")
    sys.stderr.write(usage())
    return 1


def parse(argv: list[str], options: Options) -> int | None:  # noqa: C901, PLR0911, PLR0912, PLR0915 -- one branch per option
    """Parse `argv` into `options`.

    The parser is written by hand rather than with argparse so that the native
    build and CPython print the same help and errors.

    Returns:
        None on success, or an exit status after printing help, the version or an error.
    """
    i = 0
    while i < len(argv):
        arg = argv[i]
        has_value = i + 1 < len(argv)
        value = argv[i + 1] if has_value else ""
        if arg in ("-d", "--debug"):
            options.debug = True
            i += 1
        elif arg in ("-l", "--level"):
            if not has_value:
                return die_usage(f"option '{arg}' requires an argument")
            if not (integer_arg(value) and 1 <= int(value) <= LEVEL_MAX):
                return die_usage(f"invalid level '{value}'")
            options.starting_level = int(value)
            i += 2
        elif arg == "--rotation":
            if not has_value:
                return die_usage(f"option '{arg}' requires an argument")
            if value == "classic":
                options.classic_rotation = True
            elif value == "super":
                options.classic_rotation = False
            else:
                return die_usage(f"unrecognized rotation mode '{value}'")
            i += 2
        elif arg == "--lockdown":
            if not has_value:
                return die_usage(f"option '{arg}' requires an argument")
            if value == "extended":
                options.lockdown_rule = LOCKDOWN_RULE_EXTENDED
            elif value == "infinite":
                options.lockdown_rule = LOCKDOWN_RULE_INFINITE
            elif value == "classic":
                options.lockdown_rule = LOCKDOWN_RULE_CLASSIC
            else:
                return die_usage(f"unrecognized lockdown rule '{value}'")
            i += 2
        elif arg == "--seed":
            if not has_value:
                return die_usage(f"option '{arg}' requires an argument")
            if not (integer_arg(value) and 1 <= int(value) <= MASK32):
                return die_usage(f"invalid seed '{value}'")
            options.seed = int(value)
            i += 2
        elif arg == "--theme":
            if not has_value:
                return die_usage(f"option '{arg}' requires an argument")
            if value not in ("system", "standard"):
                return die_usage(f"unrecognized color theme '{value}'")
            options.theme = value
            i += 2
        elif arg == "--no-beep":
            options.beep = False
            i += 1
        elif arg == "--no-color":
            options.color = False
            i += 1
        elif arg == "--hide-help":
            options.help = False
            i += 1
        elif arg in ("-h", "--help"):
            sys.stdout.write(usage())
            return 0
        elif arg in ("-V", "--version"):
            sys.stdout.write(f"{__version__}\n")
            return 0
        else:
            return die_usage(f"unrecognized option '{arg}'")
    return None


def play(game: Game, term: Terminal, keys: KeyDecoder) -> None:
    """Run the controller loop: wait for a key or the next timer, then act."""
    game.start()
    while game.running and not term.interrupted:
        deadline = game.next_deadline()
        timeout = 1.0
        if deadline >= 0:
            timeout = deadline - term.now()
            if timeout < 0:
                timeout = 0.0
            elif timeout > 1.0:
                timeout = 1.0

        data = term.wait_input(timeout)
        if data is None:
            game.command(QUIT)  # stdin closed
        else:
            for char in data:
                cmd = keys.feed(char, capture=game.capture)
                if cmd == ABORT:
                    term.interrupt()
                elif cmd != NO_COMMAND and game.running:
                    game.command(cmd)
        game.run_timers(term.now())
        game.flush_screen()


def run(argv: list[str]) -> int:
    """Parse `argv` and play; return the exit status."""
    options = Options()
    status = parse(argv, options)
    if status is not None:
        return status

    if not (os.isatty(0) and os.isatty(1)):
        sys.stderr.write(f"{PROG}: needs an interactive terminal\n")
        return 1
    if sys.platform == "win32":
        sys.stderr.write(f"{PROG}: Windows is not supported; play it in WSL\n")
        return 1

    keys = KeyDecoder()
    term = Terminal(keys)
    if options.debug:
        term.log("=== Debug mode enabled ===")
    game = Game(options, term)

    term.enter()
    try:
        play(game, term, keys)
        if game.gameover and not term.interrupted:
            term.wait_enter()
    finally:
        term.leave("Abort" if term.interrupted else "Quit")
    return STATUS_INTERRUPTED if term.interrupted else 0


def main(args: list[str] | None = None) -> int:
    """Run the command.

    Args:
        args: Arguments to use instead of `sys.argv[1:]`. Used by the tests.

    Returns:
        The exit status.
    """
    return run(sys.argv[1:] if args is None else args)

# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A falling-block puzzle game for the terminal: a Python port of
[shtris](https://github.com/ContentsViewer/shtris) by way of its Ruby port
[rbtris](https://github.com/eggplants/rbtris). One source tree runs on CPython (the PyPI
package) and compiles with [Imre](https://github.com/astral-experiments/imre), an
ahead-of-time compiler for a typed subset of Python, into the native binaries of the GitHub
releases. It has no runtime dependencies, deliberately: every import must also be one Imre
compiles natively.

`TODO.md` tracks the one-time repository setup that still has to be done by hand.

## Commands

Dependencies are managed with [uv](https://docs.astral.sh/uv/) and every task is
defined in `mise.toml`, which is the canonical list. `mise.toml` pins Imre.

```bash
uv sync --all-groups                   # install runtime + dev + docs groups
mise run pytest                        # run the test suite on CPython
uv run pytest tests/test_game.py::test_tspin_double  # a single test
mise run imre-check                    # check that the game and the shared tests fit Imre
mise run build-native                  # compile build/pythoris with Imre
mise run test-native                   # run the shared tests natively and diff the CLI with CPython
mise run docker                        # build the image from build/pythoris
mise run test-docker                   # play the image on a pty
mise run play                          # play on CPython
mise run ruff                          # format + autofix (uv format)
mise run ty                            # type check (uvx ty check)
mise run pymarkdown                    # markdown lint
mise run pyproject-fmt                 # normalize pyproject.toml
mise run pre-commit                    # ruff + ty + pymarkdown + pyproject-fmt + imre-check
mise run ci                            # pre-commit + pytest-cov + test-native -- CI runs it, then test-docker
mise run build                         # build sdist + wheel
mise run docs                          # pdoc API docs into ./docs
mise run pinup                         # update the pinned action and image digests
mise run renovate-validate             # check .github/renovate.json
mise run renovate-dry-run              # report what Renovate would raise, changing nothing
```

Renovate (`.github/renovate.json`) raises the action and image digests, the tools in
`mise.toml` and `uv.lock` once a month. The tool versions in `mise.toml` are exact for its
sake: it leaves a tool set to `latest` alone.

The venv is tied to the absolute repo path (`uv sync` bakes it into script shebangs). If the
repo directory gets renamed or moved, delete `.venv/` and `uv sync` again rather than debugging
"No such file or directory" / `ModuleNotFoundError` -- it is a stale interpreter path, not a
code bug.

Lint config lives in `pyproject.toml`: Ruff with `lint.select = ["ALL"]` and `line-length = 120`.
Prefer a targeted `lint.per-file-ignores` entry with a comment over a scattered `# noqa`.
Ruff's autofixes can rewrite code into forms Imre rejects (`removeprefix`, `max()` on floats,
`+=` on a string field), so run `mise run imre-check` after `mise run ruff`; `pre-commit` does.

## Architecture

In dependency order:

- **`pythoris/__init__.py`** -- `__version__`, a literal that Hatch also reads.
- **`pythoris/constants.py`** -- commands, piece tables (minos, SRS kicks, T-Spin corners),
  scoring factors and the screen layout.
- **`pythoris/rng.py`** -- xorshift32 and shtris's shuffle; `--seed N` deals what `shtris --seed N` deals.
- **`pythoris/theme.py`** -- the escape sequences of the two color themes.
- **`pythoris/keys.py`** -- `KeyDecoder` turns bytes into commands by matching the end of a
  7-byte window, as shtris does, so escape sequences need no read timeout.
- **`pythoris/terminal.py`** -- `Terminal`, the host: clock, sleep, screen writes, raw mode
  through `stty`, and the debug log. `Terminal(keys, fake=True)` is the test double.
- **`pythoris/game.py`** -- `Options` and `Game`: playfield, rules, scoring, the ticker and
  lock down timer as deadlines, and drawing into a buffer that the host flushes.
- **`pythoris/cli.py`** -- the hand-written option parser, the controller loop and `main()`.
- **`pythoris/__main__.py`** -- `python -m pythoris`, and the entry point Imre compiles.

### Writing for Imre

Imre accepts only part of Python, and `mise run imre-check` reports one error at a time.
The limits this code works around (Imre 0.2.0):

- No `termios`, `time.monotonic`, `os.urandom`, signal handlers or `importlib.metadata`.
  Raw mode goes through `stty` with `subprocess.run`, which inherits stdin; the clock is
  `time.time()`, held still if it steps back; Ctrl-C arrives as a byte because raw mode turns ISIG off.
- Method calls bind to the receiver's exact class, and callables cannot be stored in fields or
  containers. That is why the fake host is a mode of `Terminal` rather than a subclass, and why
  `tests/native.py` lists every test by hand.
- `__init__` may contain only straight-line assignments: use conditional expressions.
- Dataclass defaults must be literals. Strings in fields take no `+=`; lists take only `pop()`,
  not `pop(0)`: slice instead.
- `==` on lists or optionals, `print` of a list, `str.ljust`/`rjust`/`removeprefix`/`rfind` and
  `max()` on floats are unsupported. Use f-strings (`f"{n:>4}"`, `f"{values}"`) and comparisons.
- The CLI does not use argparse: Imre's argparse follows CPython 3.14's help layout, so its help
  could differ from the CPython that runs the package. `test-native` diffs the two.

## Versioning and releases

The version is the literal `__version__` in `pythoris/__init__.py`, not a git tag read by
uv-dynamic-versioning: the Imre build reads the source tree, which has no installed metadata.
Pushing a `v*.*.*` tag runs `release.yml`. It builds and tests a native binary on Linux x86-64,
Linux ARM64 and macOS ARM64 runners (Imre does not cross-compile), fails if the tag differs from
`__version__`, creates the GitHub release with the archives and their checksums, then publishes
the package to PyPI and the image to GHCR.

The `Dockerfile` compiles nothing: it takes the binary at `build/pythoris`, so the image holds the
one `release.yml` tested for the tag. Each architecture's image is built on its own runner, pushed
by digest, and joined into one manifest list. The image is `scratch` plus what `ldd` lists for the
binary and for `stty`, copied from a Debian stage whose glibc is new enough; that stage runs both
from the copy, so a missing library fails the build rather than the image.

## Testing conventions

Tests live in `tests/` and mirror the module split 1:1. `tests/**` has its own
`lint.per-file-ignores` block, so assertions and missing annotations are fine there.

`test_rng.py`, `test_keys.py`, `test_theme.py`, `test_game.py` and `test_play.py` (the
controller loop of `cli.py`, driven by a fake terminal's `script`) are shared: pytest runs them,
and `tests/native.py` runs them again as an Imre binary, whose output `test-native` diffs with
CPython's. Keep them to plain `assert`s on code Imre compiles, with no fixtures, and compare lists
through `helpers.ints`. Add each new shared test to `tests/native.py`; `test_native.py` fails
until you do. The runner also prints a digest of what long scripted games draw, so the diff
covers the screen bytes too. `test_cli.py` uses pytest fixtures, so only CPython runs it.

`tests/pty_drive.py` plays whole games on a pseudo-terminal and checks the exit status, the
screen and that `stty -g` is the same afterwards, except for macOS's `PENDIN` bit: the kernel
sets that state whenever `ICANON` goes back on, and `stty` cannot clear it. `test_terminal.py`
runs its scenarios on CPython, `test-native` on the native build and `test-docker` on the image,
which CI also builds on ARM64; each takes a few seconds, as the game counts down from READY
first. A scenario times its keys from a text the game shows, not from the start, so a slow start
moves nothing.

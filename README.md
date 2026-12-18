# pythoris

[![PyPI](
  <https://img.shields.io/pypi/v/pythoris?color=blue>
  )](
  <https://pypi.org/project/pythoris/>
) [![CI](
  <https://github.com/eggplants/pythoris/actions/workflows/ci.yml/badge.svg>
  )](
  <https://github.com/eggplants/pythoris/actions/workflows/ci.yml>
) [![release](
  <https://github.com/eggplants/pythoris/actions/workflows/release.yml/badge.svg>
  )](
  <https://github.com/eggplants/pythoris/actions/workflows/release.yml>
)

A Python port of [shtris](https://github.com/ContentsViewer/shtris)

The same source runs on CPython and compiles ahead of time with
[Imre](https://github.com/astral-experiments/imre) into a native binary that needs no Python.

## Installation

```bash
# mise via github release
mise use -g github:eggplants/pythoris

# mise via pipx
mise use -g pipx:pythoris

# pipx
pipx install pythoris

# pip
pip install pythoris
```

The native binary on Linux needs glibc 2.39 or newer, as Imre does. pythoris runs on Linux and
macOS; on Windows, play it in WSL.

## Docker

[![ghcr size](
  <https://ghcr-badge.egpl.dev/eggplants/pythoris/size>
)](
  <https://github.com/eggplants/pythoris/pkgs/container/pythoris>
)

The image holds the native binary and the few files it runs on (glibc, libgcc_s and stty), for
Linux x86-64 and ARM64. The game needs a terminal, so give it one with `-it`:

```bash
docker run --rm -it ghcr.io/eggplants/pythoris
docker run --rm -it ghcr.io/eggplants/pythoris --level 10 --theme system
```

## Usage

```bash
pythoris [options]
```

| Option                | Effect                                                         |
| --------------------- | -------------------------------------------------------------- |
| `-d`, `--debug`       | Append debug logs to `./.log`                                  |
| `-l`, `--level LEVEL` | Starting level, 1 to 15 (default 1)                            |
| `--rotation MODE`     | `super` (default) or `classic`                                 |
| `--lockdown RULE`     | `extended` (default), `infinite` or `classic`                  |
| `--seed SEED`         | Seed for the order of pieces, 1 to 4294967295                  |
| `--theme THEME`       | `standard` (default, 256 colors) or `system` (16 colors)       |
| `--no-color`          | Don't display colors                                           |
| `--no-beep`           | Disable beep                                                   |
| `--hide-help`         | Don't show the key help on start                               |
| `-h`, `--help`        | Show help                                                      |
| `-V`, `--version`     | Show version                                                   |

| Key                | Action           |
| ------------------ | ---------------- |
| `←` / `→`          | Move left, right |
| `z`                | Rotate left      |
| `x`, `↑`           | Rotate right     |
| `c`                | Hold             |
| `↓`                | Soft drop        |
| `Space`            | Hard drop        |
| `Tab`, `F1`        | Pause, resume    |
| `R`                | Refresh screen   |
| `C`                | Toggle color     |
| `B`                | Toggle beep      |
| `H`                | Toggle help      |
| `Q`, `Esc` `Esc`   | Quit             |
| `Ctrl-C`           | Abort            |

The numpad works too: `4` `6` move, `1` `5` `9` and `3` `7` rotate, `0` holds, `2` soft drops and `8` hard drops.

## Development

```bash
mise install
uv sync --all-groups

mise run play          # play on CPython
mise run build-native  # compile build/pythoris with Imre
mise run docker        # build the image from build/pythoris
```

### Release

1. Bump `__version__` in `pythoris/__init__.py` and commit.
1. Push a tag that matches it: `git tag vX.Y.Z && git push origin vX.Y.Z`.

## License

[MIT License](
  <https://github.com/eggplants/pythoris/blob/master/LICENSE.txt>
)

pythoris is a port of [shtris](https://github.com/ContentsViewer/shtris) by [IOE](https://github.com/ContentsViewer),
by way of its Ruby port [rbtris](https://github.com/eggplants/rbtris).
shtris is based on [bash-tetris](https://github.com/dkorolev/bash-tetris).

"""Support `python -m pythoris`, and the entry point of the Imre build."""

from __future__ import annotations

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())

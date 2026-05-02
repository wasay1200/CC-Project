#!/usr/bin/env python3
"""GeoTurtle compiler entry point.

This thin wrapper exists so that the project can be invoked the way the
project specification asks for::

    python compiler.py input.geo -o output.py
    python compiler.py input.geo --debug
    python compiler.py --interactive
"""

from __future__ import annotations

import sys

from geoturtle.cli import main


if __name__ == "__main__":
    sys.exit(main())

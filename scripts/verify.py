#!/usr/bin/env python3
"""Run every acceptance check and write docs/checks/verify.log (+ verify.json)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kit import verify  # noqa: E402


if __name__ == '__main__':
    raise SystemExit(verify.main(sys.argv[1:]))

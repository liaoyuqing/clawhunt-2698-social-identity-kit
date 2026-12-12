#!/usr/bin/env python
"""Rebuild every SVG source, PNG export and evidence sheet from brand/tokens.json."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from kit.build import build  # noqa: E402


def main() -> int:
    result = build()
    svg = [f for f in result['files'] if f.startswith('design/')]
    png = [f for f in result['files'] if f.startswith('out/')]
    evidence = [f for f in result['files'] if f.startswith('docs/')]
    print('design svg : %d' % len(svg))
    print('png export : %d' % len(png))
    print('evidence   : %d' % len(evidence))
    print('written    : %d files' % result['count'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

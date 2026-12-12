from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKENS_PATH = ROOT / 'brand' / 'tokens.json'

# Colour slots may be overridden by environment variables at build time, so a
# white-label deployment never has to edit source: KIT_PRIMARY / KIT_SECONDARY / KIT_ACCENT.
ENV_COLORS = {
    'KIT_PRIMARY': 'primary',
    'KIT_SECONDARY': 'secondary',
    'KIT_ACCENT': 'accent',
}


def normalize_hex(value: str) -> str:
    v = value.strip()
    if v.startswith('#'):
        v = v[1:]
    if len(v) != 6 or any(c not in '0123456789abcdefABCDEF' for c in v):
        raise ValueError('invalid hex colour: ' + value)
    return '#' + v.upper()


def load_tokens(path: Path | str | None = None) -> dict:
    p = Path(path) if path else TOKENS_PATH
    data = json.loads(p.read_text(encoding='utf-8'))
    for env, slot in ENV_COLORS.items():
        raw = os.environ.get(env)
        if raw:
            data['palette'][slot] = normalize_hex(raw)
    return data


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    v = normalize_hex(value)[1:]
    return (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16))


def rgb_to_hex(rgb) -> str:
    return '#%02X%02X%02X' % tuple(max(0, min(255, int(round(c)))) for c in rgb)


def mix(a: str, b: str, t: float) -> str:
    ra, rb = hex_to_rgb(a), hex_to_rgb(b)
    return rgb_to_hex(tuple(ra[i] + (rb[i] - ra[i]) * t for i in range(3)))


def relative_luminance(value: str) -> float:
    def channel(c: float) -> float:
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = hex_to_rgb(value)
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_ratio(a: str, b: str) -> float:
    la, lb = relative_luminance(a), relative_luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)

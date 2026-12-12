from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GLYPHS_PATH = ROOT / 'brand' / 'glyphs.json'
SPACE_ADVANCE = 0.35


class GlyphSet:
    """Baseline-relative text layout on top of pre-extracted glyph outlines.

    The outlines live in brand/glyphs.json, generated once from a system CJK
    bold face by scripts/extract_glyphs.py. Rendering therefore needs no font
    file and produces the same shapes on every machine.
    """

    def __init__(self, data: dict):
        self.meta = data.get('meta', {})
        self.chars = data['chars']

    @classmethod
    def load(cls, path: Path | str | None = None) -> 'GlyphSet':
        p = Path(path) if path else GLYPHS_PATH
        return cls(json.loads(p.read_text(encoding='utf-8')))

    def missing(self, text: str) -> list[str]:
        return sorted({c for c in text if c not in self.chars and c != ' '})

    def _adv(self, ch: str) -> float:
        return SPACE_ADVANCE if ch == ' ' else self.chars[ch]['adv']

    def width(self, text: str, size: float, tracking: float = 0.0) -> float:
        if not text:
            return 0.0
        total = sum(self._adv(c) for c in text) * size
        return total + tracking * (len(text) - 1)

    def ink_bbox(self, text: str, size: float, tracking: float = 0.0):
        """Return (x0, y0, x1, y1) of the inked area, origin at the left baseline."""
        x = 0.0
        boxes = []
        for ch in text:
            if ch != ' ':
                bx0, by0, bx1, by1 = self.chars[ch]['bbox']
                boxes.append((x + bx0 * size, by0 * size, x + bx1 * size, by1 * size))
            x += self._adv(ch) * size + tracking
        if not boxes:
            return (0.0, 0.0, 0.0, 0.0)
        return (
            min(b[0] for b in boxes),
            min(b[1] for b in boxes),
            max(b[2] for b in boxes),
            max(b[3] for b in boxes),
        )

    def svg_text(self, text: str, x: float, baseline: float, size: float, fill: str,
                 anchor: str = 'start', tracking: float = 0.0) -> str:
        total = self.width(text, size, tracking)
        if anchor == 'middle':
            cursor = x - total / 2
        elif anchor == 'end':
            cursor = x - total
        else:
            cursor = x
        parts = []
        for ch in text:
            if ch != ' ':
                info = self.chars[ch]
                parts.append(
                    '<path d="%s" fill="%s" transform="translate(%.3f %.3f) scale(%.4f)"/>'
                    % (info['d'], fill, cursor, baseline, size)
                )
            cursor += self._adv(ch) * size + tracking
        return ''.join(parts)

    def svg_center(self, text: str, cx: float, cy: float, size: float, fill: str,
                   tracking: float = 0.0) -> str:
        x0, y0, x1, y1 = self.ink_bbox(text, size, tracking)
        baseline = cy - (y0 + y1) / 2
        left = cx - (x0 + x1) / 2
        return self.svg_text(text, left, baseline, size, fill, tracking=tracking)

    def svg_left(self, text: str, left: float, cy: float, size: float, fill: str) -> str:
        x0, y0, x1, y1 = self.ink_bbox(text, size)
        baseline = cy - (y0 + y1) / 2
        return self.svg_text(text, left - x0, baseline, size, fill)

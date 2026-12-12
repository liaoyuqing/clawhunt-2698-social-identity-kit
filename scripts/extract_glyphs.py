#!/usr/bin/env python
"""Extract the CJK glyph outlines used by the kit into brand/glyphs.json.

Run once on a machine that has a bold CJK face. The shipped JSON makes the
build and the tests independent of any font, so a clean clone renders the same
shapes everywhere. Set KIT_FONT to point at a specific .ttf/.otf/.ttc file.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from fontTools.misc.transform import Transform
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from kit.tokens import load_tokens  # noqa: E402


def collect_chars(tokens: dict) -> list[str]:
    strings = [
        tokens['brand']['name'],
        tokens['brand']['tagline'],
        tokens['brand']['contact'],
        tokens['avatar']['seal_char'],
        tokens['signature']['sample_name'],
        tokens['signature']['sample_role'],
    ]
    strings += [c['label'] for c in tokens['covers']['items']]
    chars = set()
    for text in strings:
        chars.update(ch for ch in text if ch != ' ')
    return sorted(chars)


def candidate_fonts() -> list[Path]:
    env = os.environ.get('KIT_FONT')
    if env:
        return [Path(env)]
    paths = [
        Path('C:/Windows/Fonts/msyhbd.ttc'),
        Path('C:/Windows/Fonts/simhei.ttf'),
        Path('/System/Library/Fonts/PingFang.ttc'),
        Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'),
        Path('/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc'),
    ]
    return [p for p in paths if p.exists()]


def extract(font_path: Path, font_number: int, chars: list[str]) -> dict:
    font = TTFont(str(font_path), fontNumber=font_number)
    upm = font['head'].unitsPerEm
    cmap = font.getBestCmap()
    glyph_set = font.getGlyphSet()
    out = {}
    missing = []
    for ch in chars:
        if ord(ch) not in cmap:
            missing.append(ch)
            continue
        gname = cmap[ord(ch)]
        glyph = glyph_set[gname]
        spen = SVGPathPen(glyph_set)
        glyph.draw(TransformPen(spen, Transform(1 / upm, 0, 0, -1 / upm, 0, 0)))
        bpen = BoundsPen(glyph_set)
        glyph.draw(bpen)
        if bpen.bounds is None:
            missing.append(ch)
            continue
        x0, y0, x1, y1 = bpen.bounds
        out[ch] = {
            'adv': round(glyph.width / upm, 6),
            'bbox': [round(x0 / upm, 6), round(-y1 / upm, 6), round(x1 / upm, 6), round(-y0 / upm, 6)],
            'd': spen.getCommands(),
        }
    if missing:
        raise SystemExit('missing glyphs in %s: %s' % (font_path, ''.join(missing)))
    meta = {
        'brand_char': '会',
        'family': font['name'].getDebugName(1),
        'style': font['name'].getDebugName(2),
        'units_per_em': upm,
        'glyph_count': len(out),
        'note': 'outlines only; no font file is redistributed',
    }
    return {'meta': meta, 'chars': out}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--font', help='path to a bold CJK face (.ttf/.otf/.ttc)')
    ap.add_argument('--font-number', type=int, default=0)
    ap.add_argument('--out', default=str(ROOT / 'brand' / 'glyphs.json'))
    args = ap.parse_args()
    tokens = load_tokens()
    chars = collect_chars(tokens)
    fonts = [Path(args.font)] if args.font else candidate_fonts()
    if not fonts:
        print('no CJK bold face found; pass --font or set KIT_FONT', file=sys.stderr)
        return 2
    data = extract(fonts[0], args.font_number, chars)
    Path(args.out).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')
    print('font:', data['meta']['family'], data['meta']['style'])
    print('glyphs:', data['meta']['glyph_count'], 'chars:', ''.join(chars))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

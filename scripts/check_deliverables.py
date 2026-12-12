#!/usr/bin/env python3
"""List every deliverable with pixel size and bytes; fails when one is missing."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kit import metrics  # noqa: E402
from kit.tokens import load_tokens  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'out'
CHECKS = ROOT / 'docs' / 'checks'


def rows(tokens: dict) -> list[tuple[str, str, str, int]]:
    items = []
    for shape in ('round', 'square'):
        for size in (tokens['avatar']['master_px'], tokens['avatar']['small_test_px']):
            name = 'avatar-%s-%d.png' % (shape, size)
            p = OUT / name
            dims = metrics.image_size(p) if p.exists() else (0, 0)
            items.append((name, '%dx%d' % dims, 'avatar %s, %d px' % (shape, size),
                          p.stat().st_size if p.exists() else 0))
    for spec in tokens['banners']:
        p = OUT / (spec['name'] + '.png')
        dims = metrics.image_size(p) if p.exists() else (0, 0)
        items.append((spec['name'] + '.png', '%dx%d' % dims,
                      'banner, %s layout' % spec['layout'], p.stat().st_size if p.exists() else 0))
    for item in tokens['covers']['items']:
        p = OUT / (item['name'] + '.png')
        dims = metrics.image_size(p) if p.exists() else (0, 0)
        items.append((item['name'] + '.png', '%dx%d' % dims,
                      'cover, %s' % item['label'], p.stat().st_size if p.exists() else 0))
    for name, note in (('signature-900x300.png', 'employee signature card'),
                       ('frame-1024.png', 'avatar frame, transparent')):
        p = OUT / name
        dims = metrics.image_size(p) if p.exists() else (0, 0)
        items.append((name, '%dx%d' % dims, note, p.stat().st_size if p.exists() else 0))
    for name in ('avatar-40-evidence.png', 'covers-contact-sheet.png', 'banners-contact-sheet.png'):
        p = CHECKS / 'render' / name
        dims = metrics.image_size(p) if p.exists() else (0, 0)
        items.append(('docs/checks/render/' + name, '%dx%d' % dims, 'evidence',
                      p.stat().st_size if p.exists() else 0))
    return items


def main() -> int:
    tokens = load_tokens()
    rows_ = rows(tokens)
    missing = [r[0] for r in rows_ if r[3] == 0]
    total = sum(r[3] for r in rows_)
    lines = ['| file | pixels | role | bytes |', '| --- | --- | --- | --- |']
    lines += ['| %s | %s | %s | %d |' % r for r in rows_]
    lines.append('')
    lines.append('files=%d bytes=%d missing=%d' % (len(rows_), total, len(missing)))
    report = chr(10).join(lines) + chr(10)
    (CHECKS / 'deliverables.md').write_text(report, encoding='utf-8')
    print(report)
    return 1 if missing else 0


if __name__ == '__main__':
    raise SystemExit(main())

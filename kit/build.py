from __future__ import annotations

import json
from pathlib import Path

from . import layout
from .glyphs import GlyphSet
from .metrics import contact_sheet
from .render import downscale, render_svg, upscale
from .tokens import load_tokens

ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT / 'design'
OUT = ROOT / 'out'
CHECKS = ROOT / 'docs' / 'checks'
RENDER = CHECKS / 'render'


def _write_svg(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _bios_markdown(tokens: dict, bios: dict) -> str:
    limits = tokens['limits']['bios']
    lines = [
        '# 账号简介文案（三种长度）',
        '',
        '虚构品牌名：%s；联系方式统一为「%s」。字数按 Python len() 计（含标点，不含换行）。'
        % (bios['brand_name'], bios['contact']),
        '',
        '| 上限 | 实测字数 | 用途 | 文案 |',
        '| --- | --- | --- | --- |',
    ]
    for variant in bios['variants']:
        text = variant['text']
        assert len(text) <= variant['limit'] <= max(limits)
        lines.append('| %d | %d | %s | %s |' % (variant['limit'], len(text), variant['use'], text))
    return chr(10).join(lines) + chr(10)


def _preview(tokens: dict, bios: dict, banners, covers) -> str:
    p = tokens['palette']
    chips = ''.join(
        '<div class="chip"><span class="sw" style="background:%s"></span>%s %s</div>'
        % (p[k], k, p[k]) for k in ('primary', 'secondary', 'accent'))
    banner_html = ''.join(
        '<figure><img src="out/%s.png" alt="%s"><figcaption>%dx%d px</figcaption></figure>'
        % (b['name'], b['name'], b['width'], b['height']) for b in banners)
    cover_html = ''.join(
        '<figure class="cover"><img src="out/%s.png" alt="%s"><figcaption>%s</figcaption></figure>'
        % (c['name'], c['label'], c['label']) for c in covers)
    bio_rows = ''.join(
        '<tr><td>%d 字以内</td><td>%d</td><td>%s</td></tr>'
        % (v['limit'], len(v['text']), v['text']) for v in bios['variants'])
    return ''.join([
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">',
        '<title>会员空间平台 · 社交账号形象套件</title>',
        '<style>',
        'body{margin:0;padding:40px;background:#F4F1EA;color:#1F2A44;font:16px/1.7 "Microsoft YaHei",sans-serif}',
        'h1{font-size:30px;margin:0 0 6px}h2{font-size:20px;margin:34px 0 12px}',
        '.meta{color:#6B6A66;font-size:14px}.chips{display:flex;gap:14px;margin:16px 0}',
        '.chip{display:flex;align-items:center;gap:8px;font-size:14px}',
        '.sw{width:22px;height:22px;border-radius:4px;display:inline-block;border:1px solid #C9C1B0}',
        '.row{display:flex;flex-wrap:wrap;gap:22px}figure{margin:0;background:#fff;border:1px solid #E2DCCC;padding:10px}',
        'figure img{display:block;max-width:100%}figcaption{font-size:13px;color:#6B6A66;margin-top:6px}',
        '.avatars img{width:220px}.small{image-rendering:pixelated;width:80px}',
        'table{border-collapse:collapse;background:#fff}td,th{border:1px solid #E2DCCC;padding:8px 10px;font-size:14px;text-align:left}',
        '</style></head><body>',
        '<h1>会员空间平台 · 社交账号形象套件</h1>',
        '<p class="meta">虚构演示品牌；所有图形为矢量生成，文案为示例。色板可经 KIT_PRIMARY / KIT_SECONDARY / KIT_ACCENT 覆写。</p>',
        '<div class="chips">' + chips + '</div>',
        '<h2>头像（1024 px 母版与 40 px 实测）</h2>',
        '<div class="row avatars">',
        '<figure><img src="out/avatar-round-1024.png"><figcaption>圆形裁切安全版 1024</figcaption></figure>',
        '<figure><img src="out/avatar-square-1024.png"><figcaption>方形裁切安全版 1024</figcaption></figure>',
        '<figure><img class="small" src="out/avatar-round-40.png"><figcaption>圆形 40×40 实际像素</figcaption></figure>',
        '<figure><img class="small" src="out/avatar-square-40.png"><figcaption>方形 40×40 实际像素</figcaption></figure>',
        '</div>',
        '<h2>主页横幅（四种尺寸）</h2><div class="row">' + banner_html + '</div>',
        '<h2>精选封面（六个主题）</h2><div class="row">' + cover_html + '</div>',
        '<h2>员工签名档与头像框</h2><div class="row">',
        '<figure><img src="out/signature-900x300.png" style="width:520px"><figcaption>签名档模板 900×300</figcaption></figure>',
        '<figure><img src="out/frame-1024.png" style="width:220px"><figcaption>头像框模板 1024（透明背景）</figcaption></figure>',
        '</div>',
        '<h2>简介文案</h2><table><tr><th>上限</th><th>实测字数</th><th>文案</th></tr>' + bio_rows + '</table>',
        '<p class="meta">语气指南见 docs/tone-of-voice.md；验收判据见 docs/AC-MATRIX.md。</p>',
        '</body></html>',
    ])


def build(tokens: dict | None = None, glyphs: GlyphSet | None = None) -> dict:
    tokens = tokens or load_tokens()
    glyphs = glyphs or GlyphSet.load()
    a = tokens['avatar']
    s = a['master_px']
    written: list[str] = []

    # --- avatars: two crop-safe masters, 40 px proofs, vector 40 px renders
    for shape in ('round', 'square'):
        text = layout.avatar_svg(tokens, glyphs, shape)
        _write_svg(DESIGN / ('avatar-%s-%d.svg' % (shape, s)), text)
        render_svg(text, OUT / ('avatar-%s-%d.png' % (shape, s)))
        downscale(OUT / ('avatar-%s-%d.png' % (shape, s)), OUT / ('avatar-%s-%d.png' % (shape, a['small_test_px'])), a['small_test_px'])
        render_svg(text, RENDER / ('avatar-%s-40-vector.png' % shape), width_px=a['small_test_px'])
        written += ['design/avatar-%s-%d.svg' % (shape, s), 'out/avatar-%s-%d.png' % (shape, s)]

    # --- banners
    for spec in tokens['banners']:
        text = layout.banner_svg(tokens, glyphs, spec)
        _write_svg(DESIGN / (spec['name'] + '.svg'), text)
        render_svg(text, OUT / (spec['name'] + '.png'), width_px=spec['width'])
        written += ['design/%s.svg' % spec['name'], 'out/%s.png' % spec['name']]

    # --- featured covers
    for item in tokens['covers']['items']:
        text = layout.cover_svg(tokens, glyphs, item)
        _write_svg(DESIGN / (item['name'] + '.svg'), text)
        render_svg(text, OUT / (item['name'] + '.png'), width_px=tokens['covers']['size_px'])
        written += ['design/%s.svg' % item['name'], 'out/%s.png' % item['name']]

    # --- employee signature card and photo frame
    sig = layout.signature_svg(tokens, glyphs)
    _write_svg(DESIGN / 'signature-900x300.svg', sig)
    render_svg(sig, OUT / 'signature-900x300.png')
    frame = layout.frame_svg(tokens, glyphs)
    _write_svg(DESIGN / 'frame-1024.svg', frame)
    render_svg(frame, OUT / 'frame-1024.png', alpha=True)
    written += ['design/signature-900x300.svg', 'design/frame-1024.svg',
                'out/signature-900x300.png', 'out/frame-1024.png']

    # --- 40 px evidence: 1:1 tiles plus 5x nearest-neighbour zoom
    for shape in ('round', 'square'):
        upscale(OUT / ('avatar-%s-40.png' % shape), 5, RENDER / ('avatar-%s-40-zoom.png' % shape))
    contact_sheet(
        [
            [
                {'path': OUT / ('avatar-round-%d.png' % s), 'width': 220, 'label': 'round master 1024 px', 'note': 'full size render' },
                {'path': OUT / ('avatar-square-%d.png' % s), 'width': 220, 'label': 'square master 1024 px', 'note': 'full size render' },
            ],
            [
                {'path': OUT / 'avatar-round-40.png', 'width': 40, 'label': '40 px actual', 'note': 'Lanczos downscale' },
                {'path': OUT / 'avatar-square-40.png', 'width': 40, 'label': '40 px actual', 'note': 'square crop' },
                {'path': RENDER / 'avatar-round-40-zoom.png', 'width': 200, 'label': '40 px at 5x', 'note': 'pixel zoom, no smoothing' },
                {'path': RENDER / 'avatar-round-40-vector.png', 'width': 40, 'label': '40 px vector', 'note': 'rendered at 40 px' },
            ],
        ],
        RENDER / 'avatar-40-evidence.png',
        width=1360, height=640,
    )
    contact_sheet(
        [[{'path': OUT / (c['name'] + '.png'), 'width': 200, 'label': c['label'], 'note': c['icon'] + ' icon'} for c in tokens['covers']['items'][:3]],
         [{'path': OUT / (c['name'] + '.png'), 'width': 200, 'label': c['label'], 'note': c['icon'] + ' icon'} for c in tokens['covers']['items'][3:]]],
        RENDER / 'covers-contact-sheet.png',
        width=760, height=580,
    )
    contact_sheet(
        [[{'path': OUT / (b['name'] + '.png'), 'width': 420, 'label': '%dx%d' % (b['width'], b['height']), 'note': b['layout'] + ' layout'} for b in tokens['banners'][:2]],
         [{'path': OUT / (b['name'] + '.png'), 'width': 420, 'label': '%dx%d' % (b['width'], b['height']), 'note': b['layout'] + ' layout'} for b in tokens['banners'][2:]]],
        RENDER / 'banners-contact-sheet.png',
        width=980, height=760,
    )
    written += ['docs/checks/render/avatar-40-evidence.png', 'docs/checks/render/covers-contact-sheet.png',
                'docs/checks/render/banners-contact-sheet.png']

    # --- copy of record
    bios = json.loads((ROOT / 'brand' / 'bios.json').read_text(encoding='utf-8'))
    (ROOT / 'bios').mkdir(parents=True, exist_ok=True)
    (ROOT / 'bios' / 'bios.md').write_text(_bios_markdown(tokens, bios), encoding='utf-8')
    written.append('bios/bios.md')
    (ROOT / 'preview.html').write_text(_preview(tokens, bios, tokens['banners'], tokens['covers']['items']), encoding='utf-8')
    written.append('preview.html')
    return {'files': written, 'count': len(written), 'tokens': tokens}

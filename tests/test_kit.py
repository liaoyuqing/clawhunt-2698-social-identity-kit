"""Unit tests for the generator plus falsification tests for the checker."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from kit import metrics, verify
from kit.glyphs import GlyphSet
from kit.tokens import contrast_ratio, load_tokens, normalize_hex

ROOT = Path(__file__).resolve().parent.parent


def test_env_override_repaints_palette(monkeypatch):
    monkeypatch.setenv('KIT_SECONDARY', '#00FF00')
    tokens = load_tokens()
    assert tokens['palette']['secondary'] == '#00FF00'


def test_invalid_hex_is_rejected():
    for bad in ('', '#12345', 'zzzzzz', '#1234567'):
        with pytest.raises(ValueError):
            normalize_hex(bad)


def test_contrast_ratio_known_values():
    assert round(contrast_ratio('#000000', '#FFFFFF'), 2) == 21.0
    assert round(contrast_ratio('#1F2A44', '#1F2A44'), 2) == 1.0


def test_biographies_fit_their_limits():
    bios = json.loads((ROOT / 'brand' / 'bios.json').read_text(encoding='utf-8'))
    assert [v['limit'] for v in bios['variants']] == [30, 70, 150]
    for variant in bios['variants']:
        assert 0 < len(variant['text']) <= variant['limit']
        assert verify.PHONE_RE.search(variant['text']) is None
        assert verify.EMAIL_RE.search(variant['text']) is None


def test_phone_and_email_rules_are_falsifiable():
    dirty = '会员空间平台 联系人 13800138000 邮箱 hello@example.com'
    assert verify.PHONE_RE.search(dirty)
    assert verify.EMAIL_RE.search(dirty)
    assert not verify.URL_RE.search('通过会员端联系管家')


def test_banner_names_equal_pixel_sizes():
    for spec in load_tokens()['banners']:
        size = metrics.image_size(ROOT / 'out' / (spec['name'] + '.png'))
        assert size == (spec['width'], spec['height'])
        assert '%dx%d' % size in spec['name']


def test_covers_share_one_layout():
    tokens = load_tokens()
    p = tokens['palette']
    ring = 'r="%d"' % tokens['covers']['ring_radius']
    for item in tokens['covers']['items']:
        svg = (ROOT / 'design' / (item['name'] + '.svg')).read_text(encoding='utf-8')
        assert 'width="512" height="512" fill="%s"' % p['primary'] in svg
        assert ring in svg
        assert svg.count('<image') == 0


def test_glyph_set_covers_brand_copy():
    glyphs = GlyphSet.load()
    tokens = load_tokens()
    text = tokens['brand']['name'] + tokens['brand']['tagline'] + tokens['avatar']['seal_char']
    assert glyphs.missing(text) == []
    assert glyphs.width(text, 100) > 0


def test_every_acceptance_check_passes():
    results = verify.run_all()
    failed = [(r['id'], r['detail']) for r in results if not r['ok']]
    assert not failed, failed

from __future__ import annotations

import math

from . import svg
from .glyphs import GlyphSet
from .tokens import mix


def _palette(tokens: dict) -> dict:
    return tokens['palette']


def _seal(glyphs: GlyphSet, cx: float, cy: float, radius: float, disc: str, ink: str, ring: str = 'none') -> str:
    """Sand disc with the brand character 会 cut out in the primary colour."""
    size = radius * 1.40
    body = svg.circle(cx, cy, radius, fill=disc, stroke=ring, stroke_width=max(2, radius * 0.05))
    body += glyphs.svg_center(glyphs.meta['brand_char'], cx, cy, size, ink)
    return body


def avatar_svg(tokens: dict, glyphs: GlyphSet, shape: str = 'round') -> str:
    a = tokens['avatar']
    p = _palette(tokens)
    s = a['master_px']
    body = ''
    if shape == 'round':
        body += svg.circle(s / 2, s / 2, s / 2, fill=p['primary'])
        body += svg.circle(s / 2, s / 2, a['ring_radius'], stroke=p['secondary'], stroke_width=a['ring_stroke'])
    elif shape == 'square':
        # full-bleed background so any square crop keeps the brand colour,
        # with an inset rounded frame echoing the round master
        inset = a['square_inset']
        body += svg.rect(0, 0, s, s, fill=p['primary'])
        body += svg.rect(inset, inset, s - 2 * inset, s - 2 * inset,
                         rx=a['square_radius'] - inset,
                         stroke=p['secondary'], stroke_width=a['ring_stroke'])
    else:
        raise ValueError('shape must be round or square')
    body += glyphs.svg_center(a['seal_char'], s / 2, a['seal_center_y'], a['seal_px'], p['secondary'])
    body += svg.rect(s / 2 - a['bar_width'] / 2, a['bar_y'], a['bar_width'], a['bar_height'],
                      fill=p['accent'], rx=a['bar_height'] / 2)
    return svg.close(svg.header(s, s) + body)


def _motif(tokens: dict, glyphs: GlyphSet, cx: float, cy: float, r: float,
           factors=(1.30, 1.60, 1.90)) -> str:
    """Three concentric archway domes behind the seal disc, the visual through-line."""
    p = _palette(tokens)
    tint = mix(p['primary'], p['secondary'], 0.16)
    parts = []
    for k in factors:
        parts.append(svg.path(svg.arc_polyline(cx, cy, r * k, 180, 360),
                              stroke=tint, stroke_width=max(2.0, r * 0.030)))
    return ''.join(parts)


def banner_svg(tokens: dict, glyphs: GlyphSet, spec: dict) -> str:
    p = _palette(tokens)
    w, h = spec['width'], spec['height']
    layout = spec['layout']
    name = tokens['brand']['name']
    tagline = tokens['brand']['tagline']
    margin = w * 0.070
    parts = [svg.rect(0, 0, w, h, fill=p['primary'])]

    if layout == 'stack':
        r = h * 0.150
        cy = h * 0.31
        word_size = h * 0.135
        tag_size = h * 0.055
        parts.append(_motif(tokens, glyphs, w / 2, cy, r, (1.30, 1.60, 1.90)))
        parts.append(_seal(glyphs, w / 2, cy, r, p['secondary'], p['primary']))
        parts.append(glyphs.svg_center(name, w / 2, h * 0.610, word_size, p['secondary']))
        parts.append(glyphs.svg_center(tagline, w / 2, h * 0.725, tag_size,
                                        mix(p['secondary'], p['primary'], 0.25)))
        bar_w = h * 0.120
        parts.append(svg.rect(w / 2 - bar_w / 2, h * 0.115, bar_w, max(4, h * 0.012),
                              fill=p['accent'], rx=max(2, h * 0.006)))
    else:
        tight = layout == 'split-tight'
        r = h * (0.260 if tight else 0.300)
        word_size = h * (0.185 if tight else 0.190)
        tag_size = h * (0.072 if tight else 0.078)
        seal_cx = w - margin - r
        parts.append(_motif(tokens, glyphs, seal_cx, h * 0.5, r, (1.05, 1.30, 1.55)))
        parts.append(glyphs.svg_left(name, margin, h * (0.470 if tight else 0.450), word_size, p['secondary']))
        parts.append(glyphs.svg_left(tagline, margin, h * (0.700 if tight else 0.715), tag_size,
                                     mix(p['secondary'], p['primary'], 0.25)))
        parts.append(svg.rect(margin, h * 0.185, h * 0.180, max(4, h * 0.016),
                              fill=p['accent'], rx=max(2, h * 0.008)))
        parts.append(_seal(glyphs, seal_cx, h * 0.5, r, p['secondary'], p['primary']))
    return svg.close(svg.header(w, h) + ''.join(parts))


def _icon(name: str, stroke: str, accent: str, sw: float) -> str:
    """Six vector icons, all on the same 200 x 200 grid with one accent detail."""
    s = dict(stroke=stroke, stroke_width=sw)
    if name == 'arches':
        out = ''
        for half, top in ((88, -82), (63, -58), (38, -34)):
            out += svg.path(
                'M %.1f 84 L %.1f %.1f A %.1f %.1f 0 0 1 %.1f %.1f L %.1f 84'
                % (-half, -half, top + half, half, half, half, top + half, half), **s)
        return out
    if name == 'shield':
        out = svg.path('M 0 -90 L 74 -56 L 74 2 Q 74 62 0 92 Q -74 62 -74 2 L -74 -56 Z', **s)
        out += svg.path('M -26 2 L -8 22 L 26 -16', fill='none', stroke=accent, stroke_width=sw)
        return out
    if name == 'calendar':
        out = svg.rect(-84, -66, 168, 148, rx=16, **s)
        out += svg.path('M -84 -18 L 84 -18', **s)
        out += svg.path('M -40 -92 L -40 -52 M 40 -92 L 40 -52', **s)
        out += svg.circle(-34, 26, 11, fill=accent)
        out += svg.rect(14, 12, 30, 30, rx=6, **s)
        return out
    if name == 'nodes':
        out = svg.circle(-54, 0, 30, **s)
        out += svg.circle(54, 0, 30, **s)
        out += svg.path('M -22 0 L 22 0', **s)
        out += svg.path('M 0 -16 L 16 0 L 0 16 L -16 0 Z', fill=accent, stroke=accent, stroke_width=2)
        return out
    if name == 'mic':
        out = svg.rect(-30, -94, 60, 104, rx=30, **s)
        out += svg.path('M -50 8 Q -50 58 0 58 Q 50 58 50 8', **s)
        out += svg.path('M 0 58 L 0 84 M -32 86 L 32 86', **s)
        out += svg.circle(0, -44, 8, fill=accent)
        return out
    if name == 'bubble':
        out = svg.rect(-86, -76, 172, 118, rx=26, **s)
        out += svg.path('M -34 42 L -8 42 L -34 80 Z', **s)
        out += svg.circle(-42, -18, 7, fill=stroke)
        out += svg.circle(0, -18, 7, fill=accent)
        out += svg.circle(42, -18, 7, fill=stroke)
        return out
    raise ValueError('unknown icon: ' + name)


def cover_svg(tokens: dict, glyphs: GlyphSet, item: dict) -> str:
    p = _palette(tokens)
    c = tokens['covers']
    s = c['size_px']
    cx = cy = s / 2
    parts = [svg.rect(0, 0, s, s, fill=p['primary'])]
    parts.append(svg.circle(cx, cy, c['ring_radius'], stroke=p['secondary'], stroke_width=c['ring_stroke']))
    # Accent segment on the ring, 40 deg .. 140 deg (bottom of the disc).
    parts.append(svg.path(svg.arc_polyline(cx, cy, c['ring_radius'], 40, 140),
                          stroke=p['accent'], stroke_width=c['ring_stroke']))
    icon = _icon(item['icon'], p['secondary'], p['accent'], c['icon_stroke'])
    parts.append(svg.group(icon, ident='icon', translate=(cx, c['icon_center_y'])))
    parts.append(svg.group(glyphs.svg_center(item['label'], cx, c['label_center_y'],
                                             c['label_size'], p['secondary']), ident='label'))
    return svg.close(svg.header(s, s) + ''.join(parts))


def signature_svg(tokens: dict, glyphs: GlyphSet) -> str:
    p = _palette(tokens)
    sg = tokens['signature']
    w, h = sg['width'], sg['height']
    quiet = mix(p['primary'], p['secondary'], 0.25)
    line = mix(p['primary'], p['secondary'], 0.65)
    photo_fill = mix(p['secondary'], p['primary'], 0.16)
    figure = mix(p['secondary'], p['primary'], 0.55)
    parts = [svg.rect(0, 0, w, h, fill=p['secondary'])]
    parts.append(svg.rect(0, 0, 12, h, fill=p['primary']))
    photo = svg.circle(0, 0, sg['photo_r'], fill=photo_fill)
    photo += svg.circle(0, -22, 30, fill=figure)
    photo += svg.path('M -50 56 Q -50 12 0 12 Q 50 12 50 56 Z', fill=figure)
    photo += svg.circle(0, 0, sg['photo_r'], stroke=p['primary'], stroke_width=5)
    parts.append(svg.group(photo, ident='photo', translate=(sg['photo_cx'], sg['photo_cy'])))
    parts.append(svg.rect(272, 62, 56, 8, fill=p['accent'], rx=4))
    parts.append(glyphs.svg_left(tokens['signature']['sample_name'], 272, 118, 44, p['primary']))
    parts.append(glyphs.svg_left(sg['sample_role'], 272, 168, 26, quiet))
    parts.append(svg.rect(272, 202, 582, 2, fill=line))
    parts.append(glyphs.svg_left(tokens['brand']['name'], 272, 246, 26, p['primary']))
    contact = tokens['brand']['contact']
    parts.append(glyphs.svg_text(contact, 854, 252, 22, quiet, anchor='end'))
    return svg.close(svg.header(w, h) + ''.join(parts))


def frame_svg(tokens: dict, glyphs: GlyphSet) -> str:
    p = _palette(tokens)
    f = tokens['frame']
    s = f['size_px']
    cx = cy = s / 2
    parts = [svg.circle(cx, cy, f['ring_radius'], stroke=p['secondary'], stroke_width=f['ring_stroke'])]
    parts.append(svg.path(svg.arc_polyline(cx, cy, f['ring_radius'], -58, -12),
                          stroke=p['accent'], stroke_width=f['ring_stroke'] * 0.55))
    parts.append(svg.circle(f['badge_cx'], f['badge_cy'], f['badge_r'], fill=p['secondary']))
    parts.append(glyphs.svg_center(tokens['avatar']['seal_char'], f['badge_cx'], f['badge_cy'],
                                   f['seal_px'] * 1.35, p['primary']))
    return svg.close(svg.header(s, s) + ''.join(parts))

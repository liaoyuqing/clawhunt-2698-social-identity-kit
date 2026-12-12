from __future__ import annotations


def header(width: float, height: float) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
        'viewBox="0 0 %d %d">' % (int(width), int(height), int(width), int(height))
    )


def rect(x, y, w, h, fill='none', rx=0, stroke='none', stroke_width=0, extra='') -> str:
    attrs = ['x="%g"' % x, 'y="%g"' % y, 'width="%g"' % w, 'height="%g"' % h,
             'fill="%s"' % fill]
    if rx:
        attrs.append('rx="%g"' % rx)
    if stroke != 'none':
        attrs.append('stroke="%s"' % stroke)
        attrs.append('stroke-width="%g"' % stroke_width)
    if extra:
        attrs.append(extra)
    return '<rect %s/>' % ' '.join(attrs)


def circle(cx, cy, r, fill='none', stroke='none', stroke_width=0, extra='') -> str:
    attrs = ['cx="%g"' % cx, 'cy="%g"' % cy, 'r="%g"' % r, 'fill="%s"' % fill]
    if stroke != 'none':
        attrs.append('stroke="%s"' % stroke)
        attrs.append('stroke-width="%g"' % stroke_width)
    if extra:
        attrs.append(extra)
    return '<circle %s/>' % ' '.join(attrs)


def path(d: str, fill='none', stroke='none', stroke_width=0, stroke_linecap='round',
         stroke_linejoin='round', extra='') -> str:
    attrs = ['d="%s"' % d, 'fill="%s"' % fill]
    if stroke != 'none':
        attrs.append('stroke="%s"' % stroke)
        attrs.append('stroke-width="%g"' % stroke_width)
        attrs.append('stroke-linecap="%s"' % stroke_linecap)
        attrs.append('stroke-linejoin="%s"' % stroke_linejoin)
    if extra:
        attrs.append(extra)
    return '<path %s/>' % ' '.join(attrs)


def group(inner: str, ident: str | None = None, translate=None) -> str:
    attrs = ''
    if ident:
        attrs += ' id="%s"' % ident
    if translate:
        attrs += ' transform="translate(%g %g)"' % translate
    return '<g%s>%s</g>' % (attrs, inner)


def arch(cx: float, top: float, bottom: float, half: float, radius: float | None = None) -> str:
    r = min(half, (bottom - top) / 2) if radius is None else radius
    return 'M %.2f %.2f L %.2f %.2f A %.2f %.2f 0 0 1 %.2f %.2f L %.2f %.2f' % (
        cx - half, bottom, cx - half, top + r, r, r, cx + half, top + r, cx + half, bottom)


def arc_polyline(cx: float, cy: float, r: float, a0_deg: float, a1_deg: float,
                 steps: int = 64) -> str:
    """Approximate an arc with a polyline: exact placement, no SVG arc-flag ambiguity."""
    import math

    pts = []
    for i in range(steps + 1):
        t = math.radians(a0_deg + (a1_deg - a0_deg) * i / steps)
        pts.append('%.2f %.2f' % (cx + r * math.cos(t), cy + r * math.sin(t)))
    return 'M ' + ' L '.join(pts)


def close(inner: str) -> str:
    return inner + '</svg>'

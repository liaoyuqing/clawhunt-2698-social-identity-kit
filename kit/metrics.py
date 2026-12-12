from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int):
    """Prefer a CJK face so Chinese captions are readable; fall back to Pillow's default."""
    import os
    from pathlib import Path

    env = os.environ.get('KIT_UI_FONT')
    candidates = [Path(env)] if env else []
    candidates += [
        Path('C:/Windows/Fonts/msyh.ttc'),
        Path('/System/Library/Fonts/PingFang.ttc'),
        Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),
        Path('/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc'),
    ]
    for path in candidates:
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size, index=0)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


def image_size(path: Path | str) -> tuple[int, int]:
    with Image.open(path) as im:
        return im.size


def _dist2(a, b) -> float:
    return sum((a[i] - b[i]) ** 2 for i in range(3)) ** 0.5


def crisp_fraction(path: Path | str, colors, tolerance: float = 40.0) -> float:
    """Share of pixels that sit close to one of the design colours (no muddy greys)."""
    with Image.open(path) as im:
        pixels = list(im.convert('RGB').getdata())
    good = 0
    for px in pixels:
        if min(_dist2(px, c) for c in colors) <= tolerance:
            good += 1
    return good / len(pixels)


def mean_abs_diff(a: Path | str, b: Path | str) -> float:
    ia = Image.open(a).convert('RGB')
    ib = Image.open(b).convert('RGB')
    if ia.size != ib.size:
        raise ValueError('image sizes differ: %s vs %s' % (ia.size, ib.size))
    pa, pb = list(ia.getdata()), list(ib.getdata())
    total = 0
    for x, y in zip(pa, pb):
        total += abs(x[0] - y[0]) + abs(x[1] - y[1]) + abs(x[2] - y[2])
    return total / (3.0 * len(pa))


def opaque_share(path: Path | str) -> float:
    with Image.open(path) as im:
        if im.mode != 'RGBA':
            return 1.0
        alpha = list(im.getchannel('A').getdata())
    return sum(1 for a in alpha if a > 0) / len(alpha)


def alpha_at(path: Path | str, points) -> list[int]:
    with Image.open(path) as im:
        if im.mode != 'RGBA':
            raise ValueError('image has no alpha channel: ' + str(path))
        return [im.getpixel(p)[3] for p in points]


def contact_sheet(items, out_path: Path | str, width: int = 1400, height: int = 820,
                  background='#F4F1EA') -> tuple[int, int]:
    """Compose labelled thumbnails; every tile shows its real pixel size in the label."""
    canvas = Image.new('RGB', (width, height), background)
    draw = ImageDraw.Draw(canvas)
    font, small = _load_font(18), _load_font(15)
    y = 24
    for row in items:
        x = 32
        row_h = 0
        for item in row:
            tile_w = item['width']
            label = item['label']
            label_w = draw.textbbox((0, 0), label, font=font)[2]
            slot = max(tile_w, label_w + 6)
            if x + slot + 32 > width:
                x = 32
                y += row_h + 74
                row_h = 0
            image = Image.open(item['path']).convert('RGB')
            if image.size != (tile_w, tile_w):
                image = image.resize((tile_w, tile_w), Image.NEAREST)
            canvas.paste(image, (x, y))
            draw.rectangle([x - 1, y - 1, x + tile_w, y + tile_w], outline='#C9C1B0')
            draw.text((x, y + tile_w + 8), label, fill='#1F2A44', font=font)
            if item.get('note'):
                draw.text((x, y + tile_w + 30), item['note'], fill='#6B6A66', font=small)
            row_h = max(row_h, tile_w)
            x += slot + 48
        y += row_h + 74
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)
    return canvas.size

from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image


def render_svg(svg_text: str, out_path: Path | str, width_px: int | None = None,
               alpha: bool = False) -> tuple[int, int]:
    """Rasterise an SVG at exactly width_px pixels wide (PyMuPDF, no Cairo needed)."""
    doc = fitz.open(stream=svg_text.encode('utf-8'), filetype='svg')
    try:
        page = doc[0]
        zoom = (width_px / page.rect.width) if width_px else 1.0
        pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=alpha)
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        pix.save(str(out))
        return (pix.width, pix.height)
    finally:
        doc.close()


def downscale(src: Path | str, dst: Path | str, size: int) -> tuple[int, int]:
    """Downscale to size x size with Lanczos, the same way a platform avatar is resized."""
    im = Image.open(src).convert('RGB')
    im = im.resize((size, size), Image.LANCZOS)
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst)
    return im.size


def upscale(src: Path | str, factor: int, dst: Path | str) -> tuple[int, int]:
    im = Image.open(src).convert('RGB')
    im = im.resize((im.width * factor, im.height * factor), Image.NEAREST)
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst)
    return im.size

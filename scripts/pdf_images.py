"""Stage JPEG copies of local WebP images for PDF generation.

The website serves WebP images, but WeasyPrint embeds WebP decoded raw,
which inflates the catalogue/proposal PDFs several-fold. For PDF builds
only, convert each referenced local WebP to a temporary JPEG and rewrite
the HTML <img src> to point at it. The repository keeps only the WebP
originals; nothing here affects the generated website pages.
"""

from __future__ import annotations

import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "images"
_TMP = Path(tempfile.mkdtemp(prefix="gm-pdf-images-"))


def _jpeg_for(webp_path: Path) -> Path:
    out = _TMP / (webp_path.stem + ".jpg")
    if not out.exists():
        from PIL import Image

        with Image.open(webp_path) as im:
            im.convert("RGB").save(out, "JPEG", quality=88)
    return out


def html_with_jpeg_images(html: str) -> str:
    def repl(match: re.Match) -> str:
        src = match.group(1).split("?")[0]
        local = IMAGES / Path(src).name
        if local.suffix.lower() != ".webp" or not local.exists():
            return match.group(0)
        return f'src="{_jpeg_for(local)}"'

    return re.sub(r'src="([^"]+\.webp(?:\?[^"]*)?)"', repl, html)

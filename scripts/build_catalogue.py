#!/usr/bin/env python3
"""Build wholesale-catalogue.pdf from the live product data in products.json.

Usage (from the site root):
    python3 scripts/build_catalogue.py

WeasyPrint is only needed for this build step. If it is not installed:
    python3 -m pip install --target /root/.pdfenv weasyprint
The script adds /root/.pdfenv to sys.path when the import fails.

The PDF is generated from src/pdf/catalogue.html + src/pdf/catalogue.css.
Prices come from src/config/products.json, so the catalogue can never drift
from the website.
"""

from __future__ import annotations

import datetime as dt
import json
import struct
import sys
import zlib
from decimal import Decimal, ROUND_HALF_UP
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PDF_DIR = SRC / "pdf"

for candidate in ("/root/.pdfenv", str(Path.home() / ".pdfenv")):
    try:
        import weasyprint  # noqa: F401
        break
    except ImportError:
        if Path(candidate).is_dir() and candidate not in sys.path:
            sys.path.insert(0, candidate)

from weasyprint import HTML
from pdf_images import html_with_jpeg_images  # noqa: E402

OUT = ROOT / "wholesale-catalogue.pdf"
WATERMARK_SOFT = PDF_DIR / "watermark-soft.png"
WATERMARK_STRONG = PDF_DIR / "watermark-strong.png"
LOGO = PDF_DIR / "logo.png"


# --------------------------------------------------------------------------- PNG
def read_png_rgb(path: Path) -> tuple[int, int, bytearray]:
    """Read an 8-bit non-interlaced RGB/RGBA PNG into a flat RGB buffer."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path}: not a PNG")
    pos = 8
    idat = bytearray()
    width = height = None
    color_type = None
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            width, height, depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", chunk)
            if depth != 8 or color_type not in (2, 6) or interlace:
                raise ValueError(f"{path}: expected 8-bit RGB/RGBA PNG")
        elif kind == b"IDAT":
            idat += chunk
        pos += 12 + length

    bpp = 3 if color_type == 2 else 4
    raw = zlib.decompress(bytes(idat))
    stride = width * bpp
    out = bytearray(height * stride)
    prev = bytearray(stride)
    i = 0
    for y in range(height):
        f = raw[i]
        i += 1
        line = bytearray(raw[i:i + stride])
        i += stride
        if f == 1:
            for x in range(bpp, stride):
                line[x] = (line[x] + line[x - bpp]) & 255
        elif f == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(stride):
                a = line[x - bpp] if x >= bpp else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 255
        elif f == 4:
            for x in range(stride):
                a = line[x - bpp] if x >= bpp else 0
                b = prev[x]
                c = prev[x - bpp] if x >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 255
        out[y * stride:(y + 1) * stride] = line
        prev = line

    if color_type == 6:
        rgb = bytearray(width * height * 3)
        for k in range(width * height):
            rgb[k * 3:k * 3 + 3] = out[k * 4:k * 4 + 3]
        return width, height, rgb
    return width, height, out


def write_png_rgba(path: Path, width: int, height: int, rgba: bytearray) -> None:
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        raw += rgba[y * stride:(y + 1) * stride]

    def chunk(kind: bytes, payload: bytes) -> bytes:
        return (
            struct.pack(">I", len(payload))
            + kind
            + payload
            + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
        )

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )
    path.write_bytes(png)


def build_watermarks() -> None:
    """Turn the white-background logo into faint, flat-colour alpha watermarks.

    The logo is reduced to its silhouette (alpha from darkness) and drawn in a
    single brand green. A flat colour keeps the PNG tiny and gives a clean
    watermark instead of printing the source photo's white box.
    """
    width, height, rgb = read_png_rgb(LOGO)
    scale = 2
    small_w, small_h = width // scale, height // scale
    small_count = small_w * small_h
    alpha = bytearray(small_count)
    peak = 0
    for y in range(small_h):
        for x in range(small_w):
            total = 0
            for dy in range(scale):
                row = ((y * scale + dy) * width + x * scale) * 3
                for dx in range(scale):
                    o = row + dx * 3
                    # Distance from white: keeps green and gold parts of the
                    # mark, while the white background becomes transparent.
                    total += 255 - min(rgb[o], rgb[o + 1], rgb[o + 2])
            a = total // (scale * scale)
            alpha[y * small_w + x] = a
            if a > peak:
                peak = a
    if peak == 0:
        raise ValueError("watermark logo is completely white")

    ink = (27, 67, 50)  # --forest, so the watermark reads as a brand mark
    for out_path, max_alpha in ((WATERMARK_SOFT, 26), (WATERMARK_STRONG, 42)):
        rgba = bytearray(small_count * 4)
        for k in range(small_count):
            a = (alpha[k] * max_alpha + peak // 2) // peak
            rgba[k * 4] = ink[0]
            rgba[k * 4 + 1] = ink[1]
            rgba[k * 4 + 2] = ink[2]
            rgba[k * 4 + 3] = a
        write_png_rgba(out_path, small_w, small_h, rgba)
        print(f"watermark: {out_path.relative_to(ROOT)} ({max_alpha}/255 alpha, {small_w}px)")


# ------------------------------------------------------------------------ prices
def money(value) -> str:
    return f"₹{Decimal(str(value)):,.2f}"


def tier_price(value, discount: str) -> str:
    price = Decimal(str(value)) * (Decimal("1") - Decimal(discount))
    return f"₹{price.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):,.2f}"


def table_rows(products: list[dict]) -> str:
    rows = []
    for product in products:
        price_rows = product["price_rows"]
        for index, row in enumerate(price_rows):
            cells = []
            if index == 0:
                cells.append(
                    f'<td class="prod" rowspan="{len(price_rows)}">'
                    f'{escape(product["name"])}</td>'
                )
            unit = row.get("unit") or product["from_unit"]
            cells.append(
                f'<td class="var"><span>{escape(row["label"])}</span>'
                f"<em>{escape(unit)}</em></td>"
            )
            if row.get("price") is None:
                cells.append('<td class="ask" colspan="3">Ask us — custom quote</td>')
            elif product["group"] == "packaging":
                value = row["price"]
                cells.append(f'<td class="money list">{money(value)}</td>')
                cells.append('<td class="money">—</td><td class="money best">—</td>')
            else:
                value = row["price"]
                cells.append(f'<td class="money list">{money(value)}</td>')
                cells.append(f'<td class="money">{tier_price(value, "0.05")}</td>')
                cells.append(f'<td class="money best">{tier_price(value, "0.17")}</td>')
            rows.append("<tr>" + "".join(cells) + "</tr>")
    return (
        '<table class="rate">'
        "<colgroup>"
        '<col style="width:24%"><col style="width:34%">'
        '<col style="width:14%"><col style="width:14%"><col style="width:14%">'
        "</colgroup>"
        "<thead><tr>"
        "<th>Product</th><th>Variant</th>"
        '<th class="num">List rate</th>'
        '<th class="num">20,000+<small>5% off</small></th>'
        '<th class="num">50,000<small>17% off</small></th>'
        "</tr></thead>"
        "<tbody>" + "".join(rows) + "</tbody></table>"
    )


def photos(items: list[tuple[str, str]]) -> str:
    cells = "".join(
        f'<td><img src="../../images/{escape(src, quote=True)}" alt="{escape(alt, quote=True)}">'
        f'<div class="cap">{escape(alt)}</div></td>'
        for src, alt in items
    )
    return f'<table class="photos"><tr>{cells}</tr></table>'


def pack_block(product: dict) -> str:
    bullets = "".join(f"<li>{escape(spec)}</li>" for spec in product["specs"][:5])
    return (
        '<div class="pack">'
        '<div class="pack-photo">'
        '<img src="../../images/pencil-packaging-box-1.webp" alt="Recycled pencil packaging box">'
        "</div>"
        f'<div class="pack-side"><ul>{bullets}</ul></div>'
        "</div>"
    )


def main() -> None:
    products = json.loads((SRC / "config" / "products.json").read_text(encoding="utf-8"))["products"]
    by_group: dict[str, list[dict]] = {}
    for product in products:
        by_group.setdefault(product["group"], []).append(product)

    build_watermarks()

    issued = dt.date.today()
    valid = issued + dt.timedelta(days=14)

    def pretty(day: dt.date) -> str:
        return f"{day.day} {day.strftime('%B %Y')}"

    pencil_prices = [
        row["price"]
        for product in by_group["pencils"]
        for row in product["price_rows"]
        if row.get("price") is not None
    ]
    pen_prices = [
        row["price"]
        for product in by_group["pens"]
        for row in product["price_rows"]
        if row.get("price") is not None
    ]

    html = (PDF_DIR / "catalogue.html").read_text(encoding="utf-8")
    replacements = {
        "ISSUE_DATE": pretty(issued),
        "VALID_UNTIL": pretty(valid),
        "MIN_PENCIL": money(min(pencil_prices)),
        "MIN_PEN": money(min(pen_prices)),
        "PENCIL_PHOTOS": photos([
            ("paper-pencil-1.webp", "Paper pencil"),
            ("newspaper-pencil-1.webp", "Newspaper pencil"),
            ("seed-pencil-1.webp", "Seed pencil"),
            ("sticker-pencil-1.webp", "Sticker pencil"),
        ]),
        "PENCIL_TABLE": table_rows(by_group["pencils"]),
        "PEN_PHOTOS": photos([
            ("paper-pen-1.webp", "Paper pen"),
            ("seed-paper-pen-1.webp", "Seed paper pen"),
        ]),
        "PEN_TABLE": table_rows(by_group["pens"]),
        "PACK_BLOCK": pack_block(by_group["packaging"][0]) + table_rows(by_group["packaging"]),
    }
    for key, value in replacements.items():
        html = html.replace("{{" + key + "}}", value)

    document = HTML(string=html_with_jpeg_images(html), base_url=str(PDF_DIR)).render()
    document.write_pdf(str(OUT))
    print(f"OK: {OUT.name} — {len(document.pages)} pages, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

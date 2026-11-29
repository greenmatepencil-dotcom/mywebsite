#!/usr/bin/env python3
"""Generate the six deployable HTML pages from src/ partials and page sources.

Run from anywhere:
    python3 scripts/build.py          # write generated files to the site root
    python3 scripts/build.py --check  # verify root files are up to date
"""

from pathlib import Path
import difflib
import json
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PAGES = [
    "index.html",
    "products.html",
    "machinery.html",
    "export.html",
    "contact.html",
    "404.html",
]
BLOCKS = [
    "HEAD_START",
    "ASSETS",
    "GTAG_ASYNC",
    "ANALYTICS",
    "BODY_OPEN",
    "NAV",
    "SVG_DEFS",
    "FOOTER",
]

cfg = json.loads((SRC / "config" / "build.json").read_text(encoding="utf-8"))
partials = {
    name: (SRC / "partials" / f"{name.lower().replace('_', '-')}.html").read_text(encoding="utf-8")
    for name in BLOCKS
}


def render(text, page_cfg, page):
    values = {
        "P": page_cfg["prefix"],
        "CSS_VERSION": cfg["css_version"],
        "CTA": page_cfg["cta"],
        "HOURS": page_cfg.get("hours", cfg["defaults"]["hours"]),
        "WA_ATTRS": page_cfg.get("wa_attrs", cfg["defaults"]["wa_attrs"]),
        "CUR_HOME": "",
        "CUR_PRODUCTS": "",
        "CUR_MACHINERY": "",
        "CUR_EXPORT": "",
        "CUR_CONTACT": "",
    }
    active = page_cfg.get("active")
    if active:
        values[f"CUR_{active.upper()}"] = ' aria-current="page"'
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    gap = page_cfg.get("footer_gap", cfg["defaults"]["footer_gap"])
    text = text.replace("{{FOOTER_GAP}}\n", "\n" if gap else "")
    return text


def build_page(page):
    page_cfg = cfg["pages"][page]
    out = (SRC / "pages" / page).read_text(encoding="utf-8")
    for name in BLOCKS:
        out = out.replace("{{" + name + "}}", render(partials[name], page_cfg, page))
    out = out.replace("{{CLOSE}}", "</body>\n</html>")
    if "{{" in out or "}}" in out:
        raise ValueError(f"{page}: unresolved placeholder in generated output")
    return out


def main():
    check = "--check" in sys.argv[1:]
    generated = {page: build_page(page) for page in PAGES}
    if not check:
        for page, html in generated.items():
            (ROOT / page).write_text(html, encoding="utf-8")
        print(f"OK: generated {len(PAGES)} pages from src/")
        return

    errors = []
    for page in PAGES:
        current = (ROOT / page).read_text(encoding="utf-8")
        if current == generated[page]:
            continue
        errors.append(page)
        diff = difflib.unified_diff(
            current.splitlines(keepends=True),
            generated[page].splitlines(keepends=True),
            fromfile=page,
            tofile="generated/" + page,
            n=1,
        )
        print("".join(list(diff)[:70]))
    if errors:
        print("FAIL: out of date: " + ", ".join(errors))
        sys.exit(1)
    print(f"OK: {len(PAGES)} generated pages match src/")


if __name__ == "__main__":
    main()

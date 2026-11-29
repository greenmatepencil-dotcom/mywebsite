#!/usr/bin/env python3
"""Check that repeated blocks across the six static pages have not drifted.

Run from the site root with: python3 scripts/check_consistency.py
"""

from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PAGES = [
    "index.html",
    "products.html",
    "machinery.html",
    "export.html",
    "contact.html",
    "404.html",
]
PUBLIC_PAGES = PAGES[:-1]
SITE = "https://www.greenmatepencil.in"

REDIRECT = (
    "(function(){var h=location.hostname,p=location.protocol;"
    "if(h==='localhost'||h==='127.0.0.1'||h==='[::1]'||p==='file:')return;"
    "if(h!=='www.greenmatepencil.in'||p!=='https:')"
    "location.replace('https://www.greenmatepencil.in'+"
    "location.pathname+location.search+location.hash);})();"
)

errors = []


def check(where, condition, message):
    if not condition:
        errors.append(f"{where}: {message}")


versions = set()

for page in PAGES:
    path = ROOT / page
    if not path.exists():
        errors.append(f"{page}: file is missing")
        continue
    html = path.read_text(encoding="utf-8")

    check(page, html.startswith("<!DOCTYPE html>"),
          "must start with <!DOCTYPE html> (no leading characters)")
    check(page, html.count('<base href="/">') == 1,
          'expected exactly one <base href="/">')
    check(page, REDIRECT in html,
          "host/protocol redirect snippet is missing or outdated")
    check(page, "G-D2NVKRMKTW" in html, "GA4 measurement id is missing")
    check(page, 'class="nav-cta"' in html, "nav quote CTA is missing")

    match = re.search(r"styles\.css\?v=(\d+)", html)
    check(page, match is not None, "stylesheet cache-buster is missing")
    if match:
        versions.add(match.group(1))

    if page == "404.html":
        check(page, '<meta name="robots" content="noindex">' in html,
              "404 page should be noindex")
        check(page, 'rel="canonical"' not in html,
              "404 page should not declare a canonical URL")
    else:
        expected = SITE + ("/" if page == "index.html" else "/" + page)
        check(page, f'<link rel="canonical" href="{expected}">' in html,
              f"canonical URL should be {expected}")
        check(page, f'<meta property="og:url" content="{expected}">' in html,
              f"og:url should be {expected}")

check("styles.css", len(versions) == 1,
      f"all pages must use one CSS version; found {sorted(versions)}")
if len(versions) == 1:
    check("styles.css", (ROOT / "styles.css").exists(), "styles.css is missing")

sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
for page in PUBLIC_PAGES:
    url = SITE + ("/" if page == "index.html" else "/" + page)
    check("sitemap.xml", f"<loc>{url}</loc>" in sitemap,
          f"missing URL {url}")
check("sitemap.xml", sitemap.count("<url>") == len(PUBLIC_PAGES),
      f"expected {len(PUBLIC_PAGES)} URLs, "
      f"found {sitemap.count('<url>')}")

build_check = subprocess.run(
    [sys.executable, str(ROOT / "scripts" / "build.py"), "--check"],
    cwd=ROOT, capture_output=True, text=True,
)
if build_check.returncode != 0:
    errors.append("generated HTML is out of date; run: python3 scripts/build.py")

if errors:
    print("FAIL")
    for error in errors:
        print(f" - {error}")
    sys.exit(1)

version = next(iter(versions)) if versions else "?"
print(f"OK: {len(PAGES)} pages consistent; CSS version v{version}")

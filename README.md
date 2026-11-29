# GreenMate Pencils website

Static site deployed with GitHub Pages at https://www.greenmatepencil.in.
The `CNAME` file in this directory binds that domain. There is no framework or
backend: Pages serves the HTML files in this directory. Those six HTML files
are generated from `src/`; commit both the sources and the generated output.

## Pages

- `index.html` — home: hero, product rail, making process, reviews modal, FAQ.
- `products.html` — product catalogue, with a `wa.me` order link per product.
- `machinery.html` — machines, specs and inline YouTube demos.
- `export.html` — export information and buyer FAQ.
- `contact.html` — enquiry form; opens WhatsApp or the visitor's mail app.
- `404.html` — custom error page.

## Layout

- `styles.css` — the single shared stylesheet. Every page loads it as
  `styles.css?v=N`; bump `N` once in `src/config/build.json` when CSS changes,
  then regenerate (currently `32`).
- `images/` — shared product and machine photos. Keep the filenames stable;
  several are still placeholders (see `docs/STATUS.md`).
- `penandpencil.pdf` — catalogue linked from `products.html`.
- `robots.txt`, `sitemap.xml` — search metadata; the sitemap lists the five
  public pages.
- `src/partials/` — shared head, nav, footer, analytics and SVG blocks.
- `src/pages/` — one source file per page: page-specific metadata, structured
  data, body content and inline scripts.
- `src/config/build.json` — CSS version, path prefix, active nav item and
  small per-page footer overrides.
- `scripts/build.py` — regenerates the six HTML files from `src/`.
- `scripts/` — local checks only; not linked from the site.
- `docs/STATUS.md` — which copy of the site is live and how the surrounding
  workspace is organised.

## Working on the site

This directory is its own git repository on `main`. Work here — not in the
`mywebsite*` snapshot folders next door.

Preview locally:

```bash
python3 -m http.server 8000
# open http://localhost:8000/
```

The redirect snippet skips localhost and `<base href="/">` resolves assets
locally. On production the same files enforce `https://www.greenmatepencil.in`.

Edit files under `src/` (or `styles.css`), then regenerate before committing:

```bash
python3 scripts/build.py
python3 scripts/check_consistency.py
```

Do not hand-edit the generated `*.html` files in the site root — the next build
overwrites them. The check confirms the generated files match `src/`, that the
repeated head/nav/analytics blocks are in sync across all six pages, and that
the CSS cache-buster is consistent.

External services: GA4 (`G-D2NVKRMKTW`), Google Maps reviews iframe,
`youtube-nocookie.com` embeds, Google Fonts. Enquiries open `wa.me` or `mailto:`;
there is no server-side form handling.

See `docs/STATUS.md` for the placeholder-image list and the undeployed SEO
variant.

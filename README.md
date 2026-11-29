# GreenMate Pencils website

Static site deployed with GitHub Pages at https://www.greenmatepencil.in.
The `CNAME` file in this directory binds that domain. There is no build step,
framework, or backend: the files here are what Pages serves.

## Pages

- `index.html` — home: hero, product rail, making process, reviews modal, FAQ.
- `products.html` — product catalogue, with a `wa.me` order link per product.
- `machinery.html` — machines, specs and inline YouTube demos.
- `export.html` — export information and buyer FAQ.
- `contact.html` — enquiry form; opens WhatsApp or the visitor's mail app.
- `404.html` — custom error page.

## Layout

- `styles.css` — the single shared stylesheet. Every page loads it as
  `styles.css?v=N`; bump `N` in **all six** HTML files when CSS changes
  (currently `31`).
- `images/` — shared product and machine photos. Keep the filenames stable;
  several are still placeholders (see `docs/STATUS.md`).
- `penandpencil.pdf` — catalogue linked from `products.html`.
- `robots.txt`, `sitemap.xml` — search metadata; the sitemap lists the five
  public pages.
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

Before committing, run the consistency check:

```bash
python3 scripts/check_consistency.py
```

It verifies that the repeated head/nav/analytics blocks match across all six
pages and that the CSS cache-buster is consistent.

External services: GA4 (`G-D2NVKRMKTW`), Google Maps reviews iframe,
`youtube-nocookie.com` embeds, Google Fonts. Enquiries open `wa.me` or `mailto:`;
there is no server-side form handling.

See `docs/STATUS.md` for the placeholder-image list and the undeployed SEO
variant.

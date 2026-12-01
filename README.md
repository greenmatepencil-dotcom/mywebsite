# GreenMate Pencils website

Static site deployed with GitHub Pages at https://www.greenmatepencil.in.
The `CNAME` file in this directory binds that domain. There is no framework or
backend: Pages serves the HTML files in this directory. All 13 HTML pages are
generated from `src/`; commit both the sources and the generated output.

## Pages

- `index.html` — home: hero, product rail, making process, reviews modal, FAQ.
- `products.html` — product catalogue with price/MOQ cards, grouped sections,
  a native quick view for every product and a floating bulk order form.
- `products/<slug>.html` — seven product detail pages with gallery, prices,
  specifications, FAQs, related products, `Product` structured data and the same
  floating bulk order form.
- `machinery.html` — machines, specs and inline YouTube demos.
- `export.html` — export information and buyer FAQ.
- `contact.html` — enquiry form; opens WhatsApp or the visitor's mail app.
- `404.html` — custom error page.

Product detail pages:

- `products/paper-pencil.html`
- `products/newspaper-pencil.html`
- `products/seed-pencil.html`
- `products/sticker-pencil.html`
- `products/paper-pen.html`
- `products/seed-paper-pen.html`
- `products/pencil-packaging-box.html`

The old catalogue anchors still work: `products.html#paper-pencil`,
`products.html#seed-pencil`, and so on are the ids on the overview cards.

## Layout

- `styles.css` — the single shared stylesheet. Every page loads it as
  `styles.css?v=N`; bump `N` once in `src/config/build.json` when CSS changes,
  then regenerate (currently `50`).
- `images/` — shared product and machine photos. Keep the filenames stable;
  several are still placeholders (see `docs/STATUS.md`).
- `penandpencil.pdf` — catalogue linked from the products pages.
- `robots.txt`, `sitemap.xml` — search metadata; the sitemap lists the 12 public
  pages (everything except `404.html`), including the seven product details.
- `src/partials/` — shared head, nav, footer, analytics and SVG blocks.
- `src/pages/` — one source file per page, plus
  `src/pages/products/_template.html` for product detail pages.
- `src/config/build.json` — CSS version, path prefix, active nav item, product
  slug and small per-page footer overrides. Every product page points at the
  shared product template.
- `src/config/products.json` — the single source of truth for product names,
  slugs, prices, MOQ, GST, images, summaries, specifications, details, FAQs,
  related products, the bulk-order seed options and the bulk packaging options.
- `scripts/build.py` — regenerates the 13 HTML files from `src/` and
  `products.json`, including text, cards, quick views, bulk order rows and
  JSON-LD.
- `scripts/check_consistency.py` — verifies shared blocks, canonicals, sitemap,
  product data, visible prices, the bulk order form and JSON-LD agree.
- `docs/STATUS.md` — which copy of the site is live and how the surrounding
  workspace is organised.

## Product data and prices

Edit prices only in `src/config/products.json`. Each `price_rows` entry is used
for the visible table, the "From" price, the quick view and the structured data,
so changing a number is a one-line edit followed by:

```bash
python3 scripts/build.py
```

Headline prices read `From ₹x onwards per …`; the small `onwards` label is
display-only. The price table on each product page keeps the exact price for
that variant. The product hero shows only the headline price; MOQ, GST and the
`* Packaging and courier charges extra.` note stay in the price table, quick
view and bulk form. All products use `MOQ 150 pcs per design`. Pencils and pens
have no GST; packaging has 18% GST. All listed prices exclude GST. Products
without a confirmed variant price use an `Ask us` row instead of inventing a
number.

The floating **Bulk order** form is generated from the same file and appears on
the catalogue and on every product detail page. Every product gets a checkbox;
quantity starts empty and disabled until
the product is ticked. `seed-pencil` and `seed-paper-pen` use their
`seed_options` list, so each seed gets its own checkbox and quantity. The
packaging product uses `bulk_options`, so single-colour box, multi-colour box,
single-piece single-colour packaging and 2-piece multi-colour packaging each get
their own quantity. Any positive whole number is accepted; the form only
displays the 150 pcs MOQ as guidance. Confirming opens WhatsApp with the
selected products and quantities; the visitor still has to tap Send in WhatsApp.

To add a product, add one object to `products.json`, add its build entry in
`src/config/build.json`, and add the URL to `sitemap.xml`; the shared template
and consistency check cover the rest. The bulk form picks up the new product
automatically. Add `seed_options` for seed choices, or `bulk_options` for
selectable packaging variants.

## Working on the site

This directory is its own git repository on `main`. Work here — not in the
`mywebsite*` snapshot folders next door.

Preview locally:

```bash
python3 -m http.server 8000
# open http://localhost:8000/
```

The redirect snippet skips localhost and `<base href="/">` resolves assets
locally, including from nested product pages. On production the same files
enforce `https://www.greenmatepencil.in`.

Edit files under `src/` (or `styles.css`), then regenerate before committing:

```bash
python3 scripts/build.py
python3 scripts/check_consistency.py
```

Do not hand-edit the generated `*.html` files in the site root — the next build
overwrites them. The check confirms the generated files match `src/`, that the
repeated head/nav/analytics blocks are in sync, that the sitemap is complete,
and that every visible product price and GST label matches its JSON-LD.

External services: GA4 (`G-D2NVKRMKTW`), Google Maps reviews iframe,
`youtube-nocookie.com` embeds, Google Fonts. Enquiries open `wa.me` or `mailto:`;
there is no cart, checkout, wishlist or server-side form handling.

See `docs/STATUS.md` for the placeholder-image list and workspace history.

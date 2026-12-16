# GreenMate Pencils website

Static site deployed with GitHub Pages at https://www.greenmatepencil.in.
The `CNAME` file in this directory binds that domain. There is no framework or
backend: Pages serves the HTML files in this directory. All generated HTML
pages come from `src/`; commit both the sources and the generated output. The
hand-written `product.html` is a small noindex redirect to `products.html`.
The repository is also deployed as a Cloudflare Worker with static assets (see
`wrangler.jsonc`, `.assetsignore`, `_headers`, `_redirects` and
`docs/cloudflare-migration.md`).

## Pages

- `index.html` — home: hero, product rail, making process, reviews modal, FAQ.
- `products.html` — product catalogue with price/MOQ cards, grouped sections,
  a native quick view for every product and the sticky bulk order link.
- `products/<slug>.html` — seven product detail pages with gallery, prices,
  specifications, FAQs, related products, `Product` structured data and the same
  sticky bulk order link.
- `machinery.html` — machines, specs and inline YouTube demos.
- `export.html` — export information and buyer FAQ.
- `bulk-orders.html` — wholesale and bulk order landing page: who buys in bulk,
  order terms, how a bulk order works and a bulk FAQ.
- `contact.html` — enquiry form; posts the enquiry to a Google Form that is
  linked to a private Google Sheet, then opens WhatsApp or the visitor's mail
  app.
- `404.html` — custom error page.
- `product.html` — noindex redirect for the old `/product.html` URL.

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
  then regenerate (currently `63`).
- `images/` — shared product and machine photos. Keep the filenames stable;
  several are still placeholders (see `docs/STATUS.md`).
- `wholesale-catalogue.pdf` — printable wholesale rate card linked from the
  "Get catalog" pill on `products.html` and every product page. It is generated
  from `src/pdf/` with the live prices in `products.json`.
- `machinery-catalogue.pdf` — printable machinery catalogue, generated from the
  machine blocks on `machinery.html` and linked from the "Get catalog" pill
  beside `Get Machine Quote`.
- `penandpencil.pdf` — the legacy export catalogue, still linked from
  `export.html`.
- `robots.txt`, `sitemap.xml` — search metadata; the sitemap lists every public
  page from `src/config/build.json` (everything except `404.html`), including
  the seven product details, with image entries for the product photos.
- `_headers`, `_redirects` — Cloudflare response headers (security and cache)
  and redirects. `wrangler.jsonc` and `.assetsignore` configure the static
  assets deployment. GitHub Pages ignores all four; see
  `docs/cloudflare-migration.md`.
- `src/partials/` — shared head, nav, footer, analytics and SVG blocks.
- `src/pages/` — one source file per page, plus
  `src/pages/products/_template.html` for product detail pages.
- `src/config/build.json` — CSS version, path prefix, active nav item, product
  slug and small per-page footer overrides. Every product page points at the
  shared product template.
- `src/config/products.json` — the single source of truth for product names,
  slugs, prices, MOQ, GST, images, summaries, specifications, details, FAQs,
  related products, the bulk-order seed options and the bulk packaging options.
- `src/config/integrations.json` — the Google Form `formResponse` action and the
  `entry.*` field IDs that save enquiries, plus the alert email. See
  [`docs/google-sheet-setup.md`](docs/google-sheet-setup.md). The older
  Apps Script version is kept in `docs/google-apps-script.gs` for reference only;
  the live site does not use it.
- `src/pdf/` — source HTML, print CSS, fonts and watermark artwork for
  `wholesale-catalogue.pdf`.
- `scripts/build.py` — regenerates the 13 HTML files from `src/` and
  `products.json`, including text, cards, quick views, bulk order rows and
  JSON-LD.
- `scripts/build_catalogue.py` — builds `wholesale-catalogue.pdf` from
  `src/pdf/` and the live prices in `products.json` (see below).
- `.github/workflows/refresh-catalogue.yml` — rebuilds the generated pages and
  that PDF every Monday and when product prices or `src/pdf/` change, so the
  website and the printed 14-day validity never drift apart.
- `scripts/check_consistency.py` — verifies shared blocks, canonicals, sitemap,
  product data, visible prices, the bulk order form, FAQ schema, the enquiry
  form and JSON-LD agree.
- `docs/STATUS.md` — which copy of the site is live and how the surrounding
  workspace is organised.

## Product data and prices

Edit prices only in `src/config/products.json`. Each `price_rows` entry is used
for the visible table, the "From" price, the quick view and the structured data,
so changing a number is a one-line edit followed by:

```bash
python3 scripts/build.py
python3 scripts/build_catalogue.py   # keeps the wholesale PDF in sync
python3 scripts/build_machinery_catalogue.py   # keeps the machinery PDF in sync
```

Headline prices read `From ₹x onwards per …`; the small `onwards` label is
display-only. The price table on each product page keeps the exact price for
that variant. The product hero shows only the headline price; MOQ, GST and the
`* Packaging and courier charges extra.` note stay in the price table, quick
view and bulk form. All products use `MOQ 150 pcs per design`. Pencils and pens
have no GST; packaging has 18% GST. All listed prices exclude GST. Products
without a confirmed variant price use an `Ask us` row instead of inventing a
number.

The **Bulk order** form is generated from the same file and lives on the bulk
orders page, opened from the hero button. The sticky **Bulk order** button on
the catalogue and on every product detail page links there. Every product gets
a checkbox; quantity starts empty and disabled until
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

## Wholesale catalogue PDF

`wholesale-catalogue.pdf` is an A4, six-page printed rate card: cover, wholesale
terms, paper pencils, paper pens, packaging, and how to order. The "Get catalog"
pill on `products.html` and all seven product pages opens it in a new tab, where
the browser's PDF viewer shows it and offers download/save.

- Every price comes from `products.json`. Each line shows the list rate plus the
  5,000+ (8% off) and 10,000+ (10% off) tiers, calculated on the total order
  quantity across all products combined. Above 10,000 pcs the card points to
  `greenmatepencil.in/bulk-orders.html`.
- The cover states the issue date and the 14-day validity, filled in at build
  time. The terms page covers the combined-quantity rule, 0% GST on pencils and
  pens, 18% GST on packaging, the ₹550 pencil die valid up to 1,00,000 prints,
  packaging design charges, MOQ 150 pcs per design and freight.
- The supplied logo is used as a large, centred, faint watermark on every page.
  `scripts/build_catalogue.py` derives the transparent watermark PNGs from
  `src/pdf/logo.png`; edit that file to change the mark.
- The PDF is not rebuilt by `build.py`. Run `scripts/build_catalogue.py` after
  changing a price or the catalogue copy. It needs WeasyPrint, which is not a
  site dependency:

```bash
python3 -m pip install --target /root/.pdfenv weasyprint
python3 scripts/build_catalogue.py
```

The script adds `/root/.pdfenv` to `sys.path` when WeasyPrint is not installed
globally. Fonts (Poppins, Inter) are bundled in `src/pdf/fonts/`, so the build
does not need network access. `export.html` and `penandpencil.pdf` are
deliberately unchanged.

## Machinery catalogue PDF

`machinery-catalogue.pdf` is an A4, eight-page machinery catalogue: cover,
line-up overview, pencil line set, rolling machine, cutting and polishing, paper
pen machine, custom builds and shipping, and how to order. The "Get catalog"
pill sits next to `Get Machine Quote` at the bottom of `machinery.html` and
opens it in a new tab.

- Machine names, descriptions, specs, photos and prices are parsed from
  `src/pages/machinery.html`, so editing a machine on the page and rebuilding
  keeps the PDF in sync. The pencil line set price is the sum of the rolling,
  dual end cutting and polishing machines.
- Shipping is shown at actuals only: wooden crate packing, local transportation
  to port and export sea freight. The pencil line set is approx. 3 CBM, the
  paper pen machine under 1 CBM, before crate packing. Preferred ports are
  Tuticorin (Thoothukudi) or Chennai, with FOB terms and CIF quoted on actual
  freight.
- The logo printing / brand printing machine appears as "available on request"
  with no invented price.
- Sources: `src/pdf/machinery.html`, `src/pdf/machinery.css` (which imports the
  shared `catalogue.css`), `src/pdf/logo.png` and the bundled fonts. Run:

```bash
python3 scripts/build_machinery_catalogue.py
```

The wholesale catalogue and `penandpencil.pdf` are not affected by this build.

## Business proposal PDFs

`pencil-business-proposal.pdf` and `paper-pen-business-proposal.pdf` are A4
investment and ROI proposals for a new manufacturing unit. Each one covers the
machine line and prices, cost per piece, monthly fixed cost, a five-month market
ramp-up (20% to 80% acceptance), break-even, payback, 15-day credit, assumptions
and next steps. The paper-pen proposal compares the packed pen with the pen-only
price.

Every figure is computed in `scripts/build_proposals.py` from the assumptions at
the top of that file (machine prices, raw-material rates, 26 working days,
7 productive hours, the 20/35/50/65/80% ramp, 10% marketing and 5% yearly
depreciation). Edit the numbers there and run:

```bash
python3 scripts/build_proposals.py
```

The HTML shell is `src/pdf/proposal.html` and the print styles are
`src/pdf/proposal.css`, which imports the shared catalogue styles. WeasyPrint is
needed, as described above. Neither PDF is linked from the site pages; they are
lead documents shared on request.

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
`youtube-nocookie.com` embeds, Google Fonts, and a Google Form that writes each
enquiry to its linked private Google Sheet. Enquiries still open `wa.me` or
`mailto:`; there is no cart, checkout, wishlist or other server-side form
handling. The form posts the row first (fire-and-forget, `no-cors`), then opens
WhatsApp/email; if the Form is unreachable the visitor can still send the
message.

See `docs/STATUS.md` for the placeholder-image list and workspace history.

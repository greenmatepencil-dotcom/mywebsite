# Workspace status

## Authoritative copy

`mywebsite-current/` is the live site baseline. It was checked against
`https://www.greenmatepencil.in/` before the current product-catalogue work:
the homepage markup and `sitemap.xml` matched the live deployment. Treat this
directory as the source of truth. The 13 root HTML files are generated from
`src/`; edit those sources and run `python3 scripts/build.py`.

This work was deployed on 2026-12-01 from commit
`153396658258980f0a3b24dc3356404725c4b3a0`. The previous live site was
`48493c269d39fede4127a74e39c5d58f27bc0f89`, tagged
`live-site-before-update` on GitHub. All 13 pages, the 12-URL sitemap and
`styles.css?v=48` are live on https://www.greenmatepencil.in.

## Other directories in `/root/site optimization`

- `mywebsite/` — an older SEO-expanded variant. It adds
  `seed-pencils.html`, `custom-logo-pencils.html` and
  `paper-pencil-machine-guide.html`, an 8-URL sitemap and `SEO_SETUP.md`.
  Those landing pages are **not deployed**: they return 404 on the live site
  and are absent from the live sitemap. Kept as reference only.
- `mywebsite-*-original/` — snapshots taken before each manual patch. For
  example, `mywebsite-v29-original/` is the state before `v30.patch`.
- `*.patch` in the parent folder — a hand-maintained change history (roughly
  `v19` through `v30`). These are not git history.

**Decision:** do not deploy the SEO variant without an explicit review. It
would need nav/footer links on every page, sitemap entries, structured data and
a GitHub push. Until then, edit only `mywebsite-current/`.

## Product catalogue expansion (live since 2026-12-01)

- `products.html` is now a grouped card catalogue: pencils, paper pens and
  packaging. Every card shows its "From" price, `MOQ 150 pcs per design`, GST
  status and a native quick view. The old card ids are unchanged, so anchors
  such as `products.html#seed-pencil` still work.
- Seven detail pages were added under `products/`: paper pencil, newspaper
  pencil, seed pencil, sticker pencil, paper pen, seed paper pen and pencil
  packaging box. Each has a gallery, price table, specifications, expandable
  details, FAQs, related products and `Product` + `BreadcrumbList` JSON-LD.
- `src/config/products.json` is the single source for product copy, images,
  prices, MOQ, GST, badges and related products. The overview cards, quick
  views, detail pages and `ItemList`/`Product` schema all come from it. Change a
  price there and run `python3 scripts/build.py`.
- Prices were raised by 25% on 2026-12-01 and round to two decimals. Current
  prices: paper pencil from ₹3.88; newspaper pencil ₹3.88; seed pencil ₹4.75
  plain and ₹4.88 with logo; sticker pencil ₹5.63 plain and ₹6.88 with seed;
  paper pen ₹4.75 plain and ₹4.88 with logo; seed paper pen ₹5.94 plain, ₹6.06
  with logo and ₹8.56 with sticker + seed; 10-pencil box ₹3.69;
  10-seed-pencil box ₹3.75; single-pencil card ₹1.50 plain or ₹3.75 with
  multi-colour print; 2-piece card ₹5.00 with multi-colour print. Headline
  prices read `From ₹x onwards`; the price table keeps the exact variant price.
- Pencils and pens have no GST; packaging has 18% GST. All listed prices exclude
  GST. The product hero now shows only the headline price; MOQ, GST and
  `* Packaging and courier charges extra.` remain in the price table, quick
  view and bulk form. The schema uses `valueAddedTaxIncluded: false` and
  `eligibleQuantity.minValue: 150`.
- Seed pencil and seed paper pen options are chilli, tomato, brinjal, spinach
  and tulsi; other seeds are "ask us". Unconfirmed colours, cap colours, sticker
  sizes, window/hang-hole options and plain 2-piece cards are intentionally
  marked "ask us" rather than invented.
- The floating **Bulk order** form generated from `products.json` appears on
  `products.html` and on all seven product detail pages. It lists all seven
  products as checkboxes, starts empty, and
  keeps each quantity disabled and blank until its product is ticked. Seed
  pencil and seed paper pen reveal their five seed options; each chosen seed has
  its own quantity. The packaging product reveals single-colour box,
  multi-colour box, single-piece single-colour packaging and 2-piece
  multi-colour packaging, each with its own quantity. Any positive whole number
  is accepted, with `MOQ 150 pcs
  per design` shown as guidance. Confirming opens a prefilled WhatsApp message;
  the visitor still has to tap Send. A "View details" click lands on a product
  page where the same floating button is available.
- `styles.css` moved to `v50` for the catalogue cards, price tables, product
  detail layout, related products, quick-view dialog and bulk order form. The
  sitemap now lists 12 public URLs. `scripts/check_consistency.py` checks all 13
  generated pages, the 7 product records, visible prices, the bulk order form
  and their JSON-LD.

## Wholesale catalogue PDF (2026-12-02)

- New `wholesale-catalogue.pdf` (A4, 6 pages): cover, wholesale terms, paper
  pencils, paper pens, packaging and how to order. The supplied logo is a large,
  centred, faint watermark on every page; the cover uses a stronger version.
- Prices are generated from `src/config/products.json`, not a separate rate
  card. Each line shows the list rate and the 20,000+ (10% off) and 50,000+
  (20% off) tiers. The discount applies to the combined quantity of all products
  in one order, before GST.
- Terms included: 0% GST on paper pencils and paper pens, 18% GST on packaging,
  GST invoice with every order; ₹550 pencil logo die valid up to 1,00,000
  prints then a new die; packaging design charges extra; MOQ 150 pcs per design;
  freight at actuals; rates valid 14 days from the issue date printed on the
  cover.
- The "Get catalog" pill on `products.html` and all seven product detail pages
  now opens `/wholesale-catalogue.pdf` in a new tab. `machinery.html`,
  `export.html` and `penandpencil.pdf` are unchanged.
- Sources: `src/pdf/catalogue.html`, `src/pdf/catalogue.css`,
  `src/pdf/logo.png`, bundled Poppins/Inter fonts and
  `scripts/build_catalogue.py`. The generated watermark PNGs are build outputs.
  Run `python3 scripts/build_catalogue.py` after a price change; it needs
  WeasyPrint in `/root/.pdfenv` (not a site dependency).
- Analytics now reports the clicked PDF's real filename instead of always
  `penandpencil.pdf`.

## Wholesale catalogue auto-refresh (2026-12-03)

- The cover prints an issue date and "rates valid 14 days", so a PDF left
  unchanged would show an expired date to future downloads.
- `.github/workflows/refresh-catalogue.yml` runs `scripts/build.py` and then
  `scripts/build_catalogue.py`, so the generated pages and the PDF are always
  rebuilt from the same `products.json`. It runs every Monday at 03:00 India
  time (Sunday 21:30 UTC) and whenever `src/config/products.json` or `src/pdf/`
  changes, committing only when the output differs. GitHub Pages then
  republishes the same URL. The workflow can also be run on demand from the
  Actions tab (`workflow_dispatch`). Editing a price on GitHub therefore updates
  the website and the buyer-facing PDF together, without waiting for the weekly
  run.
- WeasyPrint is pinned to `70.0` to match the version used to build the
  committed PDF.
- The weekly cadence keeps the printed file at most seven days old, inside the
  fourteen-day validity window. The workflow uses `contents: write`; if the bot
  push is rejected, set Settings → Actions → General → Workflow permissions to
  "Read and write".
- Each refresh adds roughly 0.9 MB to the repository. If that becomes a
  problem, switch to a longer validity window with a less frequent refresh, or
  generate the PDF only during deployment.

## Machinery catalogue PDF (2026-12-02)

- New `machinery-catalogue.pdf` (A4, 8 pages): cover, line-up overview, pencil
  line set, rolling machine, cutting and polishing, paper pen machine, custom
  builds and shipping, and how to order.
- The "Get catalog" yellow pill now sits beside `Get Machine Quote` at the
  bottom of `machinery.html` and opens `/machinery-catalogue.pdf` in a new tab.
  `export.html` and `penandpencil.pdf` are unchanged.
- Machine names, descriptions, specs, photos and prices are parsed from
  `src/pages/machinery.html`, so the PDF stays in sync with the page. The pencil
  line set price is the sum of the rolling, dual end cutting and polishing
  machines.
- Shipping is stated at actuals only: wooden crate packing, local transportation
  to port and export sea freight. The pencil line set (rolling + dual end
  cutting + polishing) is approx. 3 CBM; the paper pen machine is under 1 CBM,
  both before crate packing. Preferred ports are Tuticorin (Thoothukudi) or
  Chennai, with FOB terms and CIF quoted on actual freight.
- The logo printing / brand printing machine is listed as available on request,
  quoted separately; no price was invented for it.
- Sources: `src/pdf/machinery.html`, `src/pdf/machinery.css` (imports the shared
  `catalogue.css`), `src/pdf/logo.png`, the bundled fonts and
  `scripts/build_machinery_catalogue.py`. Run
  `python3 scripts/build_machinery_catalogue.py` after changing a machine on
  `machinery.html`.

## Placeholder images

Several JPGs in `images/` are byte-identical placeholders. Replace them in
place, keeping the filenames so HTML, structured data and Open Graph tags keep
working. Because the filenames stay the same, browsers and the CDN may serve
the old cached copies: add `?v=2` (or a new suffix) to the changed image URLs,
or rename the files and update every reference in `src/pages/`, JSON-LD and
`og:image`. Then run `python3 scripts/build.py` and redeploy.

Placeholder groups:

- "How we make a paper pencil" on `index.html` now uses eight square photos for
  all steps: `step-1-cut-paper.webp?v=3`, `step-2-apply-glue.webp?v=2`,
  `step-3-feed-machine.webp?v=2`, `step-4-dry-in-sun.webp?v=2`,
  `step-5-polish.webp?v=2`, `step-6-add-colour.webp?v=2`,
  `step-7-seed-capsule.webp?v=2` and `step-8-pack-send.webp?v=2`. Each full square
  source is fitted into a square card with no baked-in padding, so the photo
  fills the container and the printed number stays fully visible. The original
  titles and descriptions are kept as `sr-only` text and each `alt` is
  SEO-optimised. The CSS number badge is hidden on every `li.step-image`, and
  `align-self: start` keeps each dashed card tightly fitted to its square photo.
  No SVG step illustrations remain (CSS `v45`). Title, description, canonical,
  OG and structured data are unchanged.
- Why choose GreenMate on `index.html` now shows four 4:3 photos loaded with
  `?v=3` after a further zoom-out: the full square source is fitted with padding
  so no text is cropped. Files: `why-wood-free.webp`, `why-safe-for-children.webp`,
  `why-own-machines-glue.webp` and `why-made-in-sivakasi.webp`. The original four
  headings and descriptions are kept as `sr-only` text and in each image's
  `alt`, so the SEO/accessibility content is preserved while the cards show
  images (CSS `v41`).
- "How the order works" on `export.html` now shows four 4:3 step images loaded
  with `?v=2`: `how-order-enquiry.webp`, `how-order-proposal.webp`,
  `how-order-sample-factory-test.webp` and `how-order-packing-dispatch.webp`. The
  upload order matches the visible step numbers 1–4. Original step headings and
  descriptions are kept as `sr-only` text and each image has an SEO-optimised
  `alt` beginning with its step number (CSS `v42`). Title, description,
  canonical, OG and FAQ JSON-LD are unchanged.
- "What we can supply" on `export.html` now uses four full square photos loaded
  with `?v=2`: `supply-paper-pencils-pens.webp`,
  `supply-pencil-making-machines.webp`, `supply-paper-pen-machines.webp` and
  `supply-raw-materials.webp`. Each full square source is fitted with no baked-in
  padding, so the photo fills its card and the printed number stays fully
  visible. Every image already carries the number, title and description, so the
  original headings and paragraphs are kept as `sr-only` text and each link
  stays below its photo. The cards use `.supply-grid` / `.supply-card` with a
  `1 / 1` image ratio, no gaps and start-aligned cards (CSS `v46`). No text-only
  supply cards remain. Title, description, canonical, OG and JSON-LD are
  unchanged.
- Full cleanup pass: all internal links and local assets resolve (62 live URLs
  checked), metadata/canonicals/OG/JSON-LD remain stable and every image has a
  descriptive alt. No image container has empty padding — all photos fill their
  boxes with `object-fit: cover`. Step photos are true squares, so their
  declared dimensions are now 480×480. Removed unused SVG defs, the dead legacy
  `.video` handler, unused `.machine-video-box`, `.video`/`.play` and
  `footer .google-links` CSS, inline `onerror` handlers, inline
  `padding-bottom` spacing hacks and the duplicated `.wrap` section padding.
  The 404 page now loads GA4 with the unchanged `G-D2NVKRMKTW` ID. Sitemap dates
  refreshed to 2026-12-01. CSS cache-buster bumped `v46` → `v47`.
- The home-page JSON-LD graph was updated in place instead of adding the pasted
  duplicate: `LocalBusiness` now has `@id`, `Manufacturer`, `legalName`,
  `foundingDate` and `openingHoursSpecification`, and `FAQPage` now has `@id`
  and all seven questions visible on the page. The authoritative `www` URLs,
  real image paths, existing social `sameAs` links and coordinates were kept;
  the non-existent `/assets/` paths and the invalid second pasted JSON block
  were not used. Breadcrumb, product, contact and machinery schema are
  unchanged, as are title, description, canonical, OG and CSS `v46`.
- Product, machine and logo images now use buyer-intent, keyword-rich `alt` text:
  paper pencil, newspaper pencil, seed pencil, sticker pencil, paper pen, seed
  paper pen, packaging box, rolling/polishing/dual-end cutting/paper pen making
  machines, and the nav/footer logo. Gallery thumbnails repeat the same product
  alt because each button already has an `aria-label`. The brand printing
  machine alt was skipped because no such image exists yet. Image URLs, `?v=`
  values, title, description, canonical, OG, JSON-LD and CSS `v46` are
  unchanged.
- Real photos now: `newspaper-pencil-1.webp` (main), `newspaper-pencil-2.webp` and
  `newspaper-pencil-3.webp` (extra gallery thumbnails on `products.html`). All
  three are 4:3 crops loaded with `?v=2` to bypass cached placeholders. They
  are also used as the `og:image` on the public pages.
- Real photos now: `paper-pencil-1.webp` (main), `paper-pencil-2.webp` and
  `paper-pencil-3.webp` (extra gallery thumbnails on `products.html`). All three
  are 4:3 crops loaded with `?v=3`.
- Real photos now: `seed-pencil-1.webp` (main), `seed-pencil-2.webp` and
  `seed-pencil-3.webp` (extra gallery thumbnails on `products.html`). All three
  are 4:3 crops; the first two load with `?v=2`, the rotated third with `?v=3`.
- Real photos now: `sticker-pencil-1.webp` (main) and `sticker-pencil-2.webp`
  (extra gallery thumbnail on `products.html`), both 4:3 crops loaded with
  `?v=3` after a 90° left rotation. Two pixel-identical uploads were reduced
  to one photo.
- Real photos now: `pencil-packaging-box-1.webp` (main),
  `pencil-packaging-box-2.webp` and `pencil-packaging-box-3.webp` (extra gallery
  thumbnails on `products.html`), all 4:3 crops using the zoom-out padded style;
  the first two load with `?v=3` after a 90° left rotation, the third with `?v=2`.
  Two lower-detail uploads were dropped.
- Real photo now: `rolling-machine.webp` loaded with `?v=2` using the zoom-out
  padded style. It is also the `og:image` on `machinery.html`, so that page's
  social preview changed.
- All four machine images are video thumbnails: white circle with a black play
  triangle stays on the image, and clicking/tapping it replaces the image with
  the YouTube embed in the same container. Their titles ("Paper Pencil Rolling
  Machine", "Dual End Cutting Machine", "Pencil Polishing Machine" and "Paper
  Pen Making Machine") are captions below the image/iframe, so they stay visible
  during playback (CSS `v40`). Every machine block stacks the spec pill, title,
  description and spec grid above the media figure; no separate
  `.machine-video-box` buttons remain.
- One shared placeholder: `og-image.jpg`.
- Real photos now: `paper-pen-1.webp` (main), `paper-pen-2.webp` and
  `paper-pen-3.webp` (extra gallery thumbnails on `products.html`), all 4:3
  crops loaded with `?v=3` after zooming out with a padded border background.
- Real photos now: `seed-paper-pen-1.webp` (main), `seed-paper-pen-2.webp` and
  `seed-paper-pen-3.webp` (extra gallery thumbnails on `products.html`), all 4:3
  crops using the zoom-out padded style; the first two load with `?v=2`, the
  rotated third with `?v=3`.
- Real photo now: `paper-pen-machine.webp` loaded with `?v=2` using the zoom-out
  padded style. The JSON-LD machine image was updated too; the page `og:image`
  stays on the rolling machine photo.
- Real photo now: `dual-end-cutting.webp` loaded with `?v=2` using the zoom-out
  padded style. The JSON-LD machine image was updated too; the page `og:image`
  stays on the rolling machine photo.
- Real photo now: `polishing-machine.webp` loaded with `?v=3` using the zoom-out
  padded style. The first upload was the wrong image and was replaced at the
  same path; the JSON-LD machine image was updated too. The page `og:image`
  stays on the rolling machine photo.
- `images/LOGO greenmate.png` is the real logo; leave the `?v=13` query string
  alone unless the logo itself changes.

## Enquiry capture and search fixes (2026-12-03)

- The contact form builds a structured enquiry (name, phone, email, country,
  product, quantity, details, sample flag, source page, method and a unique
  reference) and posts it to a Google Form linked to the private
  **greenmatepencil crm** sheet before opening WhatsApp or the mail app. The
  form action and `entry.*` field IDs live in `src/config/integrations.json`;
  the extra context (sample flag, page, method, reference) is appended to the
  Details answer. Setup: `docs/google-sheet-setup.md`.
- The form POST is fire-and-forget (`mode: no-cors`, `keepalive`), so the
  WhatsApp/email hand-off is never blocked by Google, and the visitor can still
  send the message if the Form is unreachable. The hidden spam trap is checked
  in the browser before the POST.
- The form has a hidden spam trap, a separate quantity field, a product picker
  generated from `products.json`, and pre-selects the product from
  `contact.html?product=<slug>` (also `?sample=1` for sample requests).
- Product pages now offer **Get wholesale quote** and **Ask about a sample**
  links that carry the product into the form. Clicks and submissions send
  `quote_click`, `sample_click`, `enquiry_submit` and `generate_lead` to GA4
  with the product name.
- Product H1s are now buyer-intent phrases instead of the bare product name,
  and each product page emits `FAQPage` JSON-LD from its existing FAQs.
- `product.html` is a small `noindex` redirect to `products.html` for the bad
  URL that appeared in GA4.
- Search Console verification is still outstanding; the 12-URL sitemap is ready
  to submit once the property is verified.

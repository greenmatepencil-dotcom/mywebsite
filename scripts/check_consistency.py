#!/usr/bin/env python3
"""Check generated pages, shared blocks, product data and structured data agree.

Run from the site root with: python3 scripts/check_consistency.py
"""

from pathlib import Path
from urllib.parse import quote
from html import escape
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://www.greenmatepencil.in"

cfg = json.loads((ROOT / "src/config/build.json").read_text(encoding="utf-8"))
catalogue = json.loads((ROOT / "src/config/products.json").read_text(encoding="utf-8"))
PAGES = list(cfg["pages"])
PUBLIC_PAGES = [page for page in PAGES if page != "404.html"]
BULK_PAGE = "bulk-orders.html"
PRODUCTS = catalogue["products"]
PRODUCT_BY_SLUG = {product["slug"]: product for product in PRODUCTS}
PRODUCT_PAGES = {
    page: page_cfg["product"]
    for page, page_cfg in cfg["pages"].items()
    if page_cfg.get("product")
}
SEED_PRODUCTS = {"seed-pencil", "seed-paper-pen"}
MOQ = catalogue["moq"]
ORDER_NOTE = catalogue["order_note"]
CURRENCY = catalogue["currency"]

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


def page_url(page):
    return SITE + ("/" if page == "index.html" else "/" + page)


def money(value):
    return f"₹{value:,.2f}"


def schema_money(value):
    return f"{value:.2f}"


def priced_values(product):
    return [row["price"] for row in product["price_rows"] if row["price"] is not None]


def from_price(product):
    return min(priced_values(product))


def price_heading(product):
    return (
        f'From <strong>{money(from_price(product))}</strong> '
        '<span class="price-onwards">onwards</span> '
        f'<span class="price-unit-label">{escape(product["from_unit"], quote=True)}</span>'
    )


def copy_texts(product):
    texts = [product["meta_description"], product["summary"], product["description"]]
    texts += [item["body"] for item in product["details"]]
    texts += [item["a"] for item in product["faq"]]
    return texts


def jsonld_blocks(html):
    return [
        json.loads(block)
        for block in re.findall(
            r'<script type="application/ld\+json">\s*(.*?)\s*</script>', html, re.S
        )
    ]


def find_type(blocks, wanted):
    for block in blocks:
        if block.get("@type") == wanted:
            return block
        for node in block.get("@graph", []):
            if node.get("@type") == wanted:
                return node
    return None


def wa_message(product):
    return (
        f"Hello GreenMate Pencils, I want to order: {product['name']}.\n"
        "Please share the details."
    )


# ---------------------------------------------------------------------------
# Product data source
# ---------------------------------------------------------------------------
check("products.json", MOQ == 150, f"MOQ should be 150, found {MOQ}")
check("products.json", catalogue.get("site") == SITE, "site URL should match the canonical host")
check("products.json", CURRENCY == "INR", "currency should be INR")
check("products.json", ORDER_NOTE == "Packaging is extra. Courier charges are payable by the customer at actuals.",
      "order note should say courier charges are payable by the customer at actuals")
check("products.json", len(PRODUCTS) == len(PRODUCT_BY_SLUG),
      "product slugs must be unique")
check("products.json", len(PRODUCTS) == 7, f"expected 7 products, found {len(PRODUCTS)}")
check("products.json", len(PRODUCT_PAGES) == len(PRODUCTS),
      "build.json must configure exactly one page for every product")
check("build.json", set(PRODUCT_PAGES.values()) == set(PRODUCT_BY_SLUG),
      "every product needs exactly one configured page and no unknown slugs")
for page, slug in PRODUCT_PAGES.items():
    check("build.json", page == f"products/{slug}.html",
          f"product page path should be products/{slug}.html")

groups = {group["id"] for group in catalogue.get("groups", [])}
required = {
    "slug", "name", "h1", "category", "group", "badge", "meta_title",
    "meta_description", "summary", "description", "from_unit", "images",
    "price_rows", "specs", "details", "faq", "tax", "related",
}

for product in PRODUCTS:
    where = "products.json:" + product.get("slug", "?")
    missing = sorted(required - set(product))
    check(where, not missing, f"missing fields: {', '.join(missing)}")
    if missing:
        continue
    slug = product["slug"]
    check(where, slug.islower() and re.fullmatch(r"[a-z0-9-]+", slug) is not None,
          "slug should be lowercase letters, digits and hyphens")
    check(where, product["h1"] != product["name"] and len(product["h1"]) > len(product["name"]),
          "H1 should be a buyer-intent phrase, not just the product name")
    check(where, product["group"] in groups, f"unknown group {product['group']}")
    check(where, bool(product["images"]), "at least one image is required")
    for image in product["images"]:
        check(where, bool(image.get("src")) and bool(image.get("alt")),
              "every image needs src and alt")
        check(where, (ROOT / image.get("src", "").split("?", 1)[0]).exists(),
              f"image is missing: {image.get('src')}")
    values = priced_values(product)
    check(where, bool(values), "at least one numeric price row is required")
    for row in product["price_rows"]:
        label = row.get("label", "?")
        if row.get("price") is None:
            check(where, bool(row.get("note")), f"price row '{label}' needs an ask-us note")
        else:
            check(where, isinstance(row["price"], (int, float)) and row["price"] > 0,
                  f"price row '{label}' needs a positive price")
            check(where, bool(row.get("unit")), f"price row '{label}' needs a unit")
    tax = product["tax"]
    check(where, tax.get("rate") in (0, 18), "tax rate should be 0 or 18")
    if product["group"] == "packaging":
        check(where, tax.get("rate") == 18, "packaging must show 18% GST")
    else:
        check(where, tax.get("rate") == 0, "pencils and pens must have no GST")
    check(where, product["group"] != "packaging" or "18% GST" in tax.get("label", ""),
          "packaging tax label should mention 18% GST")
    check(where, product["group"] == "packaging" or "No GST" in tax.get("label", ""),
          "pencils and pens should say no GST")
    for related in product["related"]:
        check(where, related in PRODUCT_BY_SLUG, f"unknown related product {related}")
        check(where, related != slug, "a product cannot relate to itself")
    related_set = set(product["related"])
    check(where, len(related_set) == len(product["related"]),
          "related products must not repeat")
    check(where, len(product["faq"]) >= 3, "at least three FAQs are required")
    seeds = product.get("seed_options", [])
    if slug in SEED_PRODUCTS:
        check(where, len(seeds) == 5, "seed products should list five seed options")
        check(where, len(set(seeds)) == len(seeds), "seed options must not repeat")
        for seed in seeds:
            check(where, isinstance(seed, str) and bool(seed.strip()),
                  "every seed option needs a name")
    else:
        check(where, not seeds, "only the seed products should define seed_options")

    packaging_options = product.get("bulk_options", [])
    if product["group"] == "packaging":
        check(where, len(packaging_options) == 4,
              "packaging should list four bulk packaging options")
        check(where, len(set(packaging_options)) == len(packaging_options),
              "bulk packaging options must not repeat")
        for option in packaging_options:
            check(where, isinstance(option, str) and bool(option.strip()),
                  "every bulk packaging option needs a name")
    else:
        check(where, not packaging_options,
              "only packaging should define bulk_options")

for slug in SEED_PRODUCTS:
    check("products.json", slug in PRODUCT_BY_SLUG,
          f"seed product {slug} is missing from products.json")

# Copy must never keep an old price after a price_rows edit.
known_prices = {
    money(row["price"])
    for product in PRODUCTS
    for row in product["price_rows"]
    if row["price"] is not None
}
for product in PRODUCTS:
    where = "products.json:" + product["slug"]
    check(where, money(from_price(product)) in product["meta_description"],
          "meta description should mention the current from-price")
    for text in copy_texts(product):
        for amount in re.findall(r"₹[\d,]+(?:\.\d{1,2})?", text):
            check(where, amount in known_prices,
                  f"copy mentions a stale or unknown price: {amount}")

# The home rail must link to every product detail page.
home = (ROOT / "index.html").read_text(encoding="utf-8")
for product in PRODUCTS:
    href = f'products/{product["slug"]}.html'
    check("index.html", (f'href="{href}"' in home or f'href="/{href}"' in home) and f'data-quickview="qv-{product["slug"]}"' in home,
          f"home product rail is missing {href}")

# ---------------------------------------------------------------------------
# Every generated page
# ---------------------------------------------------------------------------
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
        expected = page_url(page)
        check(page, f'<link rel="canonical" href="{expected}">' in html,
              f"canonical URL should be {expected}")
        check(page, f'<meta property="og:url" content="{expected}">' in html,
              f"og:url should be {expected}")

check("styles.css", len(versions) == 1,
      f"all pages must use one CSS version; found {sorted(versions)}")
if len(versions) == 1:
    check("styles.css", (ROOT / "styles.css").exists(), "styles.css is missing")

# ---------------------------------------------------------------------------
# Sitemap
# ---------------------------------------------------------------------------
sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
sitemap_urls = set(re.findall(r"<loc>(.*?)</loc>", sitemap))
for page in PUBLIC_PAGES:
    url = page_url(page)
    check("sitemap.xml", url in sitemap_urls, f"missing URL {url}")
check("sitemap.xml", len(sitemap_urls) == len(PUBLIC_PAGES),
      f"expected {len(PUBLIC_PAGES)} unique URLs, found {len(sitemap_urls)}")
check("sitemap.xml", sitemap.count("<url>") == len(PUBLIC_PAGES),
      f"expected {len(PUBLIC_PAGES)} <url> entries, found {sitemap.count('<url>')}")

# ---------------------------------------------------------------------------
# Product pages and their structured data
# ---------------------------------------------------------------------------
for page, slug in PRODUCT_PAGES.items():
    where = "products.json:" + slug
    check(where, slug in PRODUCT_BY_SLUG, f"unknown product slug for {page}")
    if slug not in PRODUCT_BY_SLUG:
        continue
    product = PRODUCT_BY_SLUG[slug]
    path = ROOT / page
    if not path.exists():
        continue
    html = path.read_text(encoding="utf-8")
    values = priced_values(product)
    low, high = min(values), max(values)

    check(page, f'<meta property="og:type" content="product">' in html,
          "product pages should use og:type product")
    check(page, f'data-product-slug="{slug}"' in html,
          "product page is missing its data-product-slug")
    check(page, price_heading(product) in html,
          f"visible from-price should be {money(low)} onwards {product['from_unit']}")
    hero = re.search(r'<section class="product-hero">.*?</section>', html, re.S)
    check(page, hero is not None, "product hero is missing")
    if hero is not None:
        hero_html = hero.group(0)
        check(page, 'class="product-price"' in hero_html,
              "product hero should still show the headline price")
        for text, label in (
            (f"MOQ {MOQ} pcs per design", "MOQ"),
            (f"* {ORDER_NOTE}", "packaging and courier note"),
            (product["tax"]["note"], "GST note"),
        ):
            check(page, text not in hero_html,
                  f"product hero should not show the {label}")
    price_table = re.search(r'<div class="price-table-wrap">.*?</table>', html, re.S)
    check(page, price_table is not None, "price table is missing")
    if price_table is not None:
        check(page, "price-onwards" not in price_table.group(0),
              "price table rows should show the exact price without 'onwards'")
    check(page, f"MOQ {MOQ} pcs per design" in html,
          f"visible MOQ should be {MOQ} pcs per design")
    check(page, f"* {ORDER_NOTE}" in html,
          "visible packaging and courier note is missing")
    check(page, "Prices exclude GST" in html,
          "visible GST note is missing")
    check(page, f'href="{escape("https://wa.me/" + catalogue["whatsapp"] + "?text=" + quote(wa_message(product), safe=""), quote=True)}"' in html,
          "product WhatsApp link is missing or has the wrong message")
    check(page, f'/contact.html?product={slug}#enquiry' in html,
          "product quote link is missing")
    check(page, f'/contact.html?product={slug}&amp;sample=1#enquiry' in html,
          "product sample link is missing")

    for row in product["price_rows"]:
        check(page, escape(row["label"], quote=True) in html,
              f"price row label is missing: {row['label']}")
        if row["price"] is None:
            check(page, row.get("note", "Ask us") in html,
                  f"ask-us note is missing for {row['label']}")
        else:
            check(page, money(row["price"]) in html,
                  f"price is missing for {row['label']}: {money(row['price'])}")

    blocks = jsonld_blocks(html)
    product_ld = find_type(blocks, "Product")
    check(page, product_ld is not None, "Product JSON-LD is missing")
    if product_ld is not None:
        check(page, product_ld.get("name") == product["name"],
              "Product JSON-LD name does not match the product data")
        check(page, product_ld.get("description") == product["description"],
              "Product JSON-LD description does not match the product data")
        check(page, product_ld.get("url") == page_url(page),
              "Product JSON-LD URL does not match the canonical page")
        offers = product_ld.get("offers", {})
        check(page, offers.get("@type") == "AggregateOffer",
              "Product JSON-LD should use AggregateOffer")
        check(page, offers.get("priceCurrency") == CURRENCY,
              "Product JSON-LD currency is wrong")
        check(page, offers.get("lowPrice") == schema_money(low),
              f"Product JSON-LD lowPrice should be {schema_money(low)}")
        check(page, offers.get("highPrice") == schema_money(high),
              f"Product JSON-LD highPrice should be {schema_money(high)}")
        check(page, str(offers.get("offerCount")) == str(len(values)),
              "Product JSON-LD offerCount does not match the price rows")
        check(page, offers.get("valueAddedTaxIncluded") is False,
              "Product JSON-LD must say prices exclude GST")
        quantity = offers.get("eligibleQuantity", {})
        check(page, quantity.get("minValue") == MOQ,
              f"Product JSON-LD eligibleQuantity should use {MOQ}")
        check(page, quantity.get("unitText") == "pcs per design",
              "Product JSON-LD eligibleQuantity unit should be pcs per design")
        expected_images = [f"{SITE}/{image['src']}" for image in product["images"]]
        check(page, product_ld.get("image") == expected_images,
              "Product JSON-LD images do not match the product data")

    breadcrumb_ld = find_type(blocks, "BreadcrumbList")
    check(page, breadcrumb_ld is not None, "BreadcrumbList JSON-LD is missing")
    if breadcrumb_ld is not None:
        names = [item.get("name") for item in breadcrumb_ld.get("itemListElement", [])]
        check(page, names == ["Home", "Products", product["name"]],
              "BreadcrumbList names do not match the page")
        urls = [item.get("item") for item in breadcrumb_ld.get("itemListElement", [])]
        check(page, urls == [f"{SITE}/", f"{SITE}/products.html", page_url(page)],
              "BreadcrumbList URLs do not match the page")

    faq_ld = find_type(blocks, "FAQPage")
    check(page, faq_ld is not None, "FAQPage JSON-LD is missing")
    if faq_ld is not None:
        questions = [item.get("name") for item in faq_ld.get("mainEntity", [])]
        check(page, questions == [item["q"] for item in product["faq"]],
              "FAQPage questions do not match the product FAQs")
        answers = [item.get("acceptedAnswer", {}).get("text") for item in faq_ld.get("mainEntity", [])]
        check(page, answers == [item["a"] for item in product["faq"]],
              "FAQPage answers do not match the product FAQs")

# ---------------------------------------------------------------------------
# Catalogue cards, quick views and ItemList schema
# ---------------------------------------------------------------------------
catalogue_path = ROOT / "products.html"
if catalogue_path.exists():
    html = catalogue_path.read_text(encoding="utf-8")
    blocks = jsonld_blocks(html)
    item_list = find_type(blocks, "ItemList")
    check("products.html", item_list is not None, "ItemList JSON-LD is missing")
    if item_list is not None:
        items = item_list.get("itemListElement", [])
        check("products.html", len(items) == len(PRODUCTS),
              "ItemList should contain every product")
        for position, (item, product) in enumerate(zip(items, PRODUCTS), 1):
            check("products.html", item.get("position") == position,
                  f"ItemList position {position} is wrong")
            node = item.get("item", {})
            check("products.html", node.get("name") == product["name"],
                  f"ItemList name is wrong for {product['slug']}")
            check("products.html", node.get("url") == page_url(f"products/{product['slug']}.html"),
                  f"ItemList URL is wrong for {product['slug']}")
            offers = node.get("offers", {})
            values = priced_values(product)
            check("products.html", offers.get("lowPrice") == schema_money(min(values)),
                  f"ItemList lowPrice is wrong for {product['slug']}")
            check("products.html", offers.get("highPrice") == schema_money(max(values)),
                  f"ItemList highPrice is wrong for {product['slug']}")
            check("products.html", offers.get("valueAddedTaxIncluded") is False,
                  f"ItemList tax flag is wrong for {product['slug']}")

    for product in PRODUCTS:
        slug = product["slug"]
        values = priced_values(product)
        check("products.html", f'id="{slug}"' in html,
              f"card anchor id is missing for {slug}")
        check("products.html", f'data-product-slug="{slug}"' in html,
              f"card data slug is missing for {slug}")
        check("products.html", f'href="products/{slug}.html"' in html,
              f"card detail link is missing for {slug}")
        check("products.html", f'id="qv-{slug}"' in html,
              f"quick view dialog is missing for {slug}")
        check("products.html", f'data-quickview="qv-{slug}"' in html,
              f"quick view button is missing for {slug}")
        check("products.html", price_heading(product) in html,
              f"catalogue from-price is wrong for {slug}")
    check("products.html", f"* {ORDER_NOTE}" in html,
          "catalogue packaging and courier note is missing")

    # The bulk order form lives on the bulk orders page; the catalogue and
    # product pages link to it with the sticky button.
    bulk_path = ROOT / BULK_PAGE
    bulk_html = bulk_path.read_text(encoding="utf-8") if bulk_path.exists() else ""
    check(BULK_PAGE, bulk_html.count('id="bulk-order"') == 1,
          "bulk order dialog should appear exactly once")
    check(BULK_PAGE, 'id="bulk-order-open"' in bulk_html,
          "bulk order trigger button is missing")
    check(BULK_PAGE, 'class="bulk-fab"' not in bulk_html,
          "the bulk page should not show the sticky bulk button")
    check(BULK_PAGE, f'id="bulk-confirm"' in bulk_html and
          f'href="https://wa.me/{catalogue["whatsapp"]}"' in bulk_html,
          "bulk order WhatsApp confirm link is missing")
    check(BULK_PAGE, "encodeURIComponent(result.text)" in bulk_html,
          "bulk order message should be URL-encoded")
    check(BULK_PAGE, "Please confirm price, GST, packaging and courier." in bulk_html,
          "bulk order message should ask for price, GST, packing and courier")

    bulk_slugs = re.findall(r'data-bulk-product="([^"]+)"', bulk_html)
    check(BULK_PAGE, bulk_slugs == [product["slug"] for product in PRODUCTS],
          "bulk form should list every product once, in catalogue order")
    expected_option_rows = 0
    for product in PRODUCTS:
        slug = product["slug"]
        check(BULK_PAGE, f'data-bulk-product="{slug}"' in bulk_html,
              f"bulk form is missing {slug}")
        check(BULK_PAGE, f'data-bulk-name="{product["name"]}"' in bulk_html,
              f"bulk form name is wrong for {slug}")
        options = product.get("seed_options") or product.get("bulk_options") or []
        if options:
            kind = "seed" if product.get("seed_options") else "packaging"
            check(BULK_PAGE, f'data-bulk-kind="{kind}"' in bulk_html,
                  f"bulk form option kind is missing for {slug}")
            check(BULK_PAGE, f'aria-controls="bulk-options-{slug}"' in bulk_html,
                  f"bulk form option toggle is missing for {slug}")
            check(BULK_PAGE, f'id="bulk-options-{slug}"' in bulk_html,
                  f"bulk form option panel is missing for {slug}")
            check(BULK_PAGE,
                  re.search(
                      rf'<div[^>]*class="bulk-options"[^>]*data-bulk-options[^>]*id="bulk-options-{re.escape(slug)}"',
                      bulk_html,
                  ) is not None,
                  f"bulk form option panel needs its data hook for {slug}")
            for option in options:
                option_slug = re.sub(r"[^a-z0-9]+", "-", option.lower()).strip("-")
                check(BULK_PAGE, f'data-bulk-option="{option_slug}"' in bulk_html,
                      f"bulk form is missing {option} for {slug}")
                check(BULK_PAGE, f'data-bulk-option-name="{option}"' in bulk_html,
                      f"bulk form option name is wrong for {slug}: {option}")
            expected_option_rows += len(options)

    check(BULK_PAGE, len(re.findall(r'data-bulk-option="', bulk_html)) == expected_option_rows,
          "bulk form should render one row per seed or packaging option")
    expected_qty_inputs = (
        len([product for product in PRODUCTS
             if not (product.get("seed_options") or product.get("bulk_options"))])
        + expected_option_rows
    )
    qty_tags = re.findall(r'<input[^>]*data-bulk-qty[^>]*>', bulk_html)
    check(BULK_PAGE, len(qty_tags) == expected_qty_inputs,
          f"expected {expected_qty_inputs} bulk quantity inputs, found {len(qty_tags)}")
    for tag in qty_tags:
        check(BULK_PAGE, 'type="number"' in tag,
              "bulk quantity input should be numeric")
        check(BULK_PAGE, 'min="1"' in tag,
              "bulk quantity input should allow any positive number")
        check(BULK_PAGE, 'min="150"' not in tag,
              "bulk quantity input must not enforce the MOQ")
        check(BULK_PAGE, 'placeholder="Qty"' in tag,
              "bulk quantity input should prompt the user")
        check(BULK_PAGE, "disabled" in tag,
              "bulk quantity input should start disabled")
        check(BULK_PAGE, "value=" not in tag,
              "bulk quantity input should start empty")

    check("products.html", html.count('class="bulk-fab"') == 1,
          "catalogue should show the sticky bulk button")
    check("products.html", 'href="bulk-orders.html"' in html,
          "catalogue sticky bulk button should link to the bulk page")
    check("products.html", 'id="bulk-order"' not in html,
          "catalogue should link to the bulk page instead of embedding the form")

    for page in PRODUCT_PAGES:
        product_html = (ROOT / page).read_text(encoding="utf-8")
        check(page, product_html.count('class="bulk-fab"') == 1,
              "product page should show the sticky bulk button")
        check(page, 'href="/bulk-orders.html"' in product_html,
              "product page sticky bulk button should link to the bulk page")
        check(page, 'id="bulk-order"' not in product_html,
              "product pages should link to the bulk page instead of embedding the form")

    for page in PAGES:
        if page in ("products.html", BULK_PAGE) or page in PRODUCT_PAGES:
            continue
        page_html = (ROOT / page).read_text(encoding="utf-8")
        check(page, 'id="bulk-order"' not in page_html,
              "bulk order form should only appear on the bulk orders page")
        check(page, 'class="bulk-fab"' not in page_html,
              "bulk order button should only appear on the catalogue and product pages")

# ---------------------------------------------------------------------------
# Contact form, enquiry capture and the /product.html redirect
# ---------------------------------------------------------------------------
contact_path = ROOT / "contact.html"
if contact_path.exists():
    html = contact_path.read_text(encoding="utf-8")
    for needle, label in (
        ('id="qty"', "quantity field"),
        ('name="company"', "spam trap"),
        ('id="enquiryStatus"', "status message"),
        ("enquiryData(", "enquiry payload"),
        ("saveEnquiry(", "sheet save call"),
        ("formResponse", "Google Form response endpoint"),
        ("entry.", "Google Form field map"),
        ("generate_lead", "GA4 lead event"),
    ):
        check("contact.html", needle in html, f"contact form is missing its {label}")
    check("contact.html", "{{" not in html, "contact page has an unresolved placeholder")

redirect_path = ROOT / "product.html"
check("product.html", redirect_path.exists(), "the /product.html redirect page is missing")
if redirect_path.exists():
    html = redirect_path.read_text(encoding="utf-8")
    check("product.html", 'name="robots" content="noindex' in html,
          "the redirect page should be noindex")
    check("product.html", 'http-equiv="refresh"' in html,
          "the redirect page needs a meta refresh")
    check("product.html", 'href="https://www.greenmatepencil.in/products.html"' in html,
          "the redirect page needs a canonical products URL")

# ---------------------------------------------------------------------------
# Product process sections and products comparison table
# ---------------------------------------------------------------------------
for product in PRODUCTS:
    steps = product.get("process_steps") or []
    page = f"products/{product['slug']}.html"
    if not steps:
        continue
    html = (ROOT / page).read_text(encoding="utf-8") if (ROOT / page).exists() else ""
    check(page, product.get("process_title", "") in html, "process section title missing")
    for step in steps:
        check(page, (ROOT / step["image"]).exists(), f"process image missing: {step['image']}")
        check(page, step["image"] in html, f"process image not rendered: {step['image']}")

pen_machine_html = (ROOT / "machinery/paper-pen-making-machine.html").read_text(encoding="utf-8") if (ROOT / "machinery/paper-pen-making-machine.html").exists() else ""
check("machinery/paper-pen-making-machine.html", "How a paper pen is made" in pen_machine_html, "pen making process section missing")
for n in range(1, 9):
    check("machinery/paper-pen-making-machine.html", f"pen-step-{n}-" in pen_machine_html, f"pen process step {n} image missing")

products_html = (ROOT / "products.html").read_text(encoding="utf-8") if (ROOT / "products.html").exists() else ""
check("products.html", "Compare our pencils and pens" in products_html, "product comparison table missing")

# ---------------------------------------------------------------------------
# Machinery detail pages (hybrid hub + per-machine pages)
# ---------------------------------------------------------------------------
MACHINE_PAGES = {
    "machinery/paper-pencil-rolling-machine.html": ("₹1,40,000", "ubLkr7IJlE0", "8441 40 00", "2025-01-12T18:18:27-08:00"),
    "machinery/dual-end-cutting-machine.html": ("₹75,000", "32MafYbFaVk", "8441 10 00", "2025-01-12T18:22:42-08:00"),
    "machinery/pencil-polishing-machine.html": ("₹1,85,000", "WXgvqcEzmwI", "8460 12 00", "2026-11-18T22:17:50-08:00"),
    "machinery/paper-pen-making-machine.html": ("₹58,000", "-SBYG18pyxY", "8439 30 90", "2025-07-04T03:12:17-07:00"),
}
hub_html = (ROOT / "machinery.html").read_text(encoding="utf-8") if (ROOT / "machinery.html").exists() else ""
for page, (price, video_id, hs_code, upload_date) in MACHINE_PAGES.items():
    path = ROOT / page
    check(page, path.exists(), "machinery detail page is missing")
    if not path.exists():
        continue
    html = path.read_text(encoding="utf-8")
    check(page, price in html, f"machine price {price} missing from detail page")
    check(page, price in hub_html, f"machine price {price} missing from machinery hub (spec drift)")
    check(page, f'<h3><a href="/{page}">' in hub_html, "machinery hub title is not linked to its detail page")
    check(page, '"@type": "VideoObject"' in html, "VideoObject schema missing")
    check(page, f"embed/{video_id}" in html, "video embed ID missing from schema or player")
    check(page, f'"uploadDate": "{upload_date}"' in html, "VideoObject uploadDate missing or incorrect")
    check(page, hs_code in html, f"HS code {hs_code} missing")
    lead_time = "7 days" if page.endswith("paper-pen-making-machine.html") else "30 days"
    check(page, lead_time in html and "18-month warranty" in html,
          "lead time / warranty information missing")
    check(page, 'href="/machinery.html"' in html, "breadcrumb link back to machinery hub missing")

# ---------------------------------------------------------------------------
# Generated output
# ---------------------------------------------------------------------------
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
print(
    f"OK: {len(PAGES)} pages ({len(PRODUCT_PAGES)} product pages) consistent; "
    f"CSS v{version}"
)

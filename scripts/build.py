#!/usr/bin/env python3
"""Generate the deployable HTML pages from src/ partials, page sources and products.json.

Run from anywhere:
    python3 scripts/build.py          # write generated files to the site root
    python3 scripts/build.py --check  # verify root files are up to date
"""

from pathlib import Path
from html import escape
from urllib.parse import quote
import difflib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
SITE = "https://www.greenmatepencil.in"

BLOCKS = [
    "HEAD_START",
    "ASSETS",
    "GTAG_ASYNC",
    "ANALYTICS",
    "BODY_OPEN",
    "NAV",
    "FOOTER",
]

cfg = json.loads((SRC / "config" / "build.json").read_text(encoding="utf-8"))
catalogue = json.loads((SRC / "config" / "products.json").read_text(encoding="utf-8"))
PRODUCTS = catalogue["products"]
PRODUCT_BY_SLUG = {product["slug"]: product for product in PRODUCTS}
MOQ = catalogue["moq"]
ORDER_NOTE = catalogue["order_note"]
PAGES = list(cfg["pages"])

partials = {
    name: (SRC / "partials" / f"{name.lower().replace('_', '-')}.html").read_text(encoding="utf-8")
    for name in BLOCKS
}


def esc(value):
    return escape(str(value), quote=True)


def money(value):
    return f"₹{value:,.2f}"


def schema_money(value):
    return f"{value:.2f}"


def priced_values(product):
    return [row["price"] for row in product["price_rows"] if row["price"] is not None]


def from_price(product):
    values = priced_values(product)
    if not values:
        raise ValueError(f"{product['slug']}: no numeric price row")
    return min(values)


def product_path(product):
    return f"products/{product['slug']}.html"


def product_url(product):
    return f"{SITE}/{product_path(product)}"


def image_url(src):
    return f"{SITE}/{src}"


def moq_line():
    return f"MOQ {MOQ} pcs per design"


def tax_line(product, compact=False):
    if compact:
        return product["tax"]["label"]
    return product["tax"]["note"]


def wa_link(product, message=None):
    if message is None:
        message = (
            f"Hello GreenMate Pencils, I want to order: {product['name']}.\n"
            "Please share the details."
        )
    return f"https://wa.me/{catalogue['whatsapp']}?text={quote(message, safe='')}"


def offer_json(product):
    values = priced_values(product)
    return {
        "@type": "AggregateOffer",
        "priceCurrency": catalogue["currency"],
        "lowPrice": schema_money(min(values)),
        "highPrice": schema_money(max(values)),
        "offerCount": len(values),
        "availability": "https://schema.org/InStock",
        "valueAddedTaxIncluded": False,
        "eligibleQuantity": {
            "@type": "QuantitativeValue",
            "minValue": MOQ,
            "unitText": "pieces",
        },
        "url": product_url(product),
    }


def render_specs(product, limit=None):
    specs = product["specs"] if limit is None else product["specs"][:limit]
    items = "".join(f"<li>{esc(spec)}</li>" for spec in specs)
    return f'<ul class="specs">{items}</ul>'


def render_gallery(product):
    images = product["images"]
    main = images[0]
    thumbs = "".join(
        f'<button type="button" aria-label="Show photo {index} of {esc(product["name"])}">'
        f'<img src="{esc(image["src"])}" alt="{esc(image["alt"])}" width="480" height="360" loading="lazy"></button>'
        for index, image in enumerate(images, 1)
    )
    return (
        '<div class="gal">'
        f'<div class="mainph"><img src="{esc(main["src"])}" alt="{esc(main["alt"])}" width="480" height="360" loading="eager"></div>'
        f'<div class="thumbs">{thumbs}</div>'
        '</div>'
    )


def render_price_panel(product):
    price = from_price(product)
    return (
        f'<div class="price-panel" data-product-price="{schema_money(price)}" '
        f'data-product-moq="{MOQ}" data-product-gst="{product["tax"]["rate"]}">'
        f'<p class="product-price">From <strong>{money(price)}</strong> <span>{esc(product["from_unit"])}</span></p>'
        f'<p class="product-moq">{moq_line()} · {esc(product["tax"]["label"])}</p>'
        f'<p class="tax-note">{esc(product["tax"]["note"])}</p>'
        f'<p class="order-note">* {esc(ORDER_NOTE)}</p>'
        '</div>'
    )


def render_price_rows(product):
    rows = []
    for row in product["price_rows"]:
        if row["price"] is None:
            price_cell = f'<span class="ask">{esc(row.get("note", "Ask us"))}</span>'
            data_price = ""
        else:
            unit = f' <span class="price-unit">{esc(row.get("unit", ""))}</span>' if row.get("unit") else ""
            price_cell = f"{money(row['price'])}{unit}"
            data_price = f' data-price="{schema_money(row["price"])}"'
        rows.append(
            f'<tr><td>{esc(row["label"])}</td><td{data_price}>{price_cell}</td></tr>'
        )
    return (
        '<div class="price-table-wrap"><table class="price-table">'
        '<caption>Prices exclude GST. Packaging and courier charges are extra.</caption>'
        '<thead><tr><th scope="col">Option</th><th scope="col">Price</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody>'
        '</table></div>'
        f'<p class="note">{moq_line()}. Ask us for options not listed here.</p>'
    )


def render_details(product):
    items = "".join(
        f"<details><summary>{esc(item['title'])}</summary><p>{esc(item['body'])}</p></details>"
        for item in product["details"]
    )
    return f'<div class="details-stack">{items}</div>'


def render_faq(product):
    items = "".join(
        f"<details><summary>{esc(item['q'])}</summary><p>{esc(item['a'])}</p></details>"
        for item in product["faq"]
    )
    return f'<div class="faq-list">{items}</div>'


def render_related(product):
    cards = []
    for slug in product["related"]:
        related = PRODUCT_BY_SLUG[slug]
        cards.append(
            f'<a class="related-card" href="{esc(product_path(related))}">'
            f'<img src="{esc(related["images"][0]["src"])}" alt="{esc(related["images"][0]["alt"])}" width="160" height="120" loading="lazy">'
            f'<span><strong>{esc(related["name"])}</strong><small>From {money(from_price(related))} {esc(related["from_unit"])}</small></span>'
            '</a>'
        )
    return f'<div class="related-grid">{"".join(cards)}</div>'


def render_product_card(product):
    price = from_price(product)
    image = product["images"][0]
    return (
        f'<article class="product-card" id="{esc(product["slug"])}" '
        f'data-product-slug="{esc(product["slug"])}" data-product-price="{schema_money(price)}">'
        f'<a class="product-card-media" href="{esc(product_path(product))}" aria-label="View {esc(product["name"])} details">'
        f'<img src="{esc(image["src"])}" alt="{esc(image["alt"])}" width="480" height="360" loading="lazy">'
        f'<span class="product-badge">{esc(product["badge"])}</span>'
        '</a>'
        '<div class="product-card-body">'
        f'<p class="product-kicker">{esc(product["category"])}</p>'
        f'<h3><a href="{esc(product_path(product))}">{esc(product["name"])}</a></h3>'
        f'<p class="product-summary">{esc(product["summary"])}</p>'
        f'<p class="product-price">From <strong>{money(price)}</strong> <span>{esc(product["from_unit"])}</span></p>'
        f'<p class="product-moq">{moq_line()} · {esc(product["tax"]["label"])}</p>'
        '<div class="product-card-actions">'
        f'<a class="btn btn-green btn-sm" href="{esc(product_path(product))}">View details</a>'
        f'<button class="btn btn-ghost btn-sm" type="button" data-quickview="qv-{esc(product["slug"])}" aria-haspopup="dialog" aria-controls="qv-{esc(product["slug"])}">Quick view</button>'
        '</div></div></article>'
    )


def render_quickview(product):
    price = from_price(product)
    image = product["images"][0]
    return (
        f'<dialog class="quickview" id="qv-{esc(product["slug"])}" aria-labelledby="qv-{esc(product["slug"])}-title">'
        '<div class="qv-head">'
        f'<div><p class="product-kicker">{esc(product["category"])}</p><h3 id="qv-{esc(product["slug"])}-title">{esc(product["name"])}</h3></div>'
        '<button class="qv-close" type="button" data-close aria-label="Close quick view">&times;</button>'
        '</div>'
        '<div class="qv-body">'
        f'<div class="qv-media"><img src="{esc(image["src"])}" alt="{esc(image["alt"])}" width="480" height="360"></div>'
        '<div class="qv-info">'
        f'<p class="product-price">From <strong>{money(price)}</strong> <span>{esc(product["from_unit"])}</span></p>'
        f'<p class="product-moq">{moq_line()} · {esc(product["tax"]["label"])}</p>'
        f'{render_specs(product, limit=4)}'
        f'<p class="order-note">* {esc(ORDER_NOTE)}</p>'
        '<div class="btns">'
        f'<a class="btn btn-green btn-sm" href="{esc(product_path(product))}">View full details</a>'
        f'<a class="btn btn-ghost btn-sm" href="{esc(wa_link(product))}">Ask on WhatsApp</a>'
        '</div></div></div></dialog>'
    )


def render_product_grid(group_id):
    cards = [render_product_card(product) for product in PRODUCTS if product["group"] == group_id]
    return f'<div class="product-grid">{"".join(cards)}</div>'


def render_item_list_jsonld():
    items = []
    for position, product in enumerate(PRODUCTS, 1):
        main = product["images"][0]
        items.append(
            {
                "@type": "ListItem",
                "position": position,
                "item": {
                    "@type": "Product",
                    "name": product["name"],
                    "description": product["summary"],
                    "image": image_url(main["src"]),
                    "url": product_url(product),
                    "brand": {"@type": "Brand", "name": "GreenMate Pencils"},
                    "offers": offer_json(product),
                },
            }
        )
    data = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": items}
    return f'<script type="application/ld+json">\n{json.dumps(data, ensure_ascii=False, indent=2)}\n</script>'


def render_product_jsonld(product):
    data = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": product["name"],
        "sku": "GM-" + product["slug"].upper().replace("-", ""),
        "description": product["description"],
        "image": [image_url(image["src"]) for image in product["images"]],
        "url": product_url(product),
        "brand": {"@type": "Brand", "name": "GreenMate Pencils"},
        "category": product["category"],
        "offers": offer_json(product),
    }
    return f'<script type="application/ld+json">\n{json.dumps(data, ensure_ascii=False, indent=2)}\n</script>'


def render_breadcrumb_jsonld(product):
    data = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Products", "item": f"{SITE}/products.html"},
            {"@type": "ListItem", "position": 3, "name": product["name"], "item": product_url(product)},
        ],
    }
    return f'<script type="application/ld+json">\n{json.dumps(data, ensure_ascii=False, indent=2)}\n</script>'


def product_tokens(product):
    main = product["images"][0]
    price = from_price(product)
    return {
        "PRODUCT_META_TITLE": esc(product["meta_title"]),
        "PRODUCT_META_DESCRIPTION": esc(product["meta_description"]),
        "PRODUCT_CANONICAL": product_url(product),
        "PRODUCT_OG_IMAGE": image_url(main["src"]),
        "PRODUCT_JSONLD": render_product_jsonld(product),
        "PRODUCT_BREADCRUMB_JSONLD": render_breadcrumb_jsonld(product),
        "PRODUCT_SLUG": esc(product["slug"]),
        "PRODUCT_NAME": esc(product["name"]),
        "PRODUCT_H1": esc(product["h1"]),
        "PRODUCT_PHONE": esc(catalogue["phone_display"]),
        "PRODUCT_CATEGORY": esc(product["category"]),
        "PRODUCT_SUMMARY": esc(product["summary"]),
        "PRODUCT_BADGE": esc(product["badge"]),
        "PRODUCT_GALLERY": render_gallery(product),
        "PRODUCT_PRICE_PANEL": render_price_panel(product),
        "PRODUCT_PRICE_ROWS": render_price_rows(product),
        "PRODUCT_SPECS": render_specs(product),
        "PRODUCT_DETAILS": render_details(product),
        "PRODUCT_FAQS": render_faq(product),
        "PRODUCT_RELATED": render_related(product),
        "PRODUCT_WHATSAPP": esc(wa_link(product)),
        "PRODUCT_PRICE": money(price),
        "PRODUCT_SCHEMA_PRICE": schema_money(price),
        "PRODUCT_MOQ": str(MOQ),
        "PRODUCT_TAX_LABEL": esc(product["tax"]["label"]),
        "PRODUCT_TAX_NOTE": esc(product["tax"]["note"]),
        "PRODUCT_ORDER_NOTE": esc(ORDER_NOTE),
        "PRODUCT_PRICE_UNIT": esc(product["from_unit"]),
        "PRODUCT_IMAGE_ALT": esc(main["alt"]),
    }


def catalogue_tokens():
    return {
        "PRODUCT_ITEMLIST_JSONLD": render_item_list_jsonld(),
        "PRODUCT_GRID_PENCILS": render_product_grid("pencils"),
        "PRODUCT_GRID_PENS": render_product_grid("pens"),
        "PRODUCT_GRID_PACKAGING": render_product_grid("packaging"),
        "PRODUCT_DIALOGS": '<div class="quickviews">' + "".join(render_quickview(product) for product in PRODUCTS) + "</div>",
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
    source = page_cfg.get("source", page)
    out = (SRC / "pages" / source).read_text(encoding="utf-8")
    for name in BLOCKS:
        out = out.replace("{{" + name + "}}", render(partials[name], page_cfg, page))
    out = out.replace("{{CLOSE}}", "</body>\n</html>")

    tokens = {}
    if page_cfg.get("product"):
        slug = page_cfg["product"]
        if slug not in PRODUCT_BY_SLUG:
            raise ValueError(f"{page}: unknown product slug {slug}")
        tokens = product_tokens(PRODUCT_BY_SLUG[slug])
    elif page == "products.html":
        tokens = catalogue_tokens()
    for key in sorted(tokens, key=len, reverse=True):
        out = out.replace("{{" + key + "}}", tokens[key])

    if "{{" in out or "}}" in out:
        raise ValueError(f"{page}: unresolved placeholder in generated output")
    return out


def main():
    check = "--check" in sys.argv[1:]
    generated = {page: build_page(page) for page in PAGES}
    if not check:
        for page, html in generated.items():
            output = ROOT / page
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(html, encoding="utf-8")
        print(f"OK: generated {len(PAGES)} pages from src/ ({len(PRODUCTS)} product pages)")
        return

    errors = []
    for page in PAGES:
        output = ROOT / page
        if not output.exists():
            errors.append(page)
            print(f"{page}: generated file is missing")
            continue
        current = output.read_text(encoding="utf-8")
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

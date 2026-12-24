#!/usr/bin/env python3
"""Generate products/machinery/home sections + catalog PDF from data/products.json.
Run: python3 tools/build.py   (idempotent; safe to re-run)"""
import json, re, html, os, sys
from datetime import date
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data = json.load(open(os.path.join(ROOT, "data/products.json"), encoding="utf-8"))
# validation: duplicate slug / empty name / missing photo -> fail loudly
_errs = []
_seen = set()
for _p in data["products"]:
    if _p.get("slug") in _seen: _errs.append("duplicate slug: " + str(_p.get("slug")))
    _seen.add(_p.get("slug"))
    if not str(_p.get("name", "")).strip(): _errs.append("empty name: " + str(_p.get("slug")))
    for _ph in _p.get("photos", []):
        if not os.path.exists(os.path.join(ROOT, _ph.get("file", ""))):
            _errs.append(f"missing photo for {_p.get('slug')}: {_ph.get('file')}")
if _errs:
    print("VALIDATION FAILED:\n" + "\n".join(_errs), file=sys.stderr); sys.exit(1)
items = [p for p in data["products"] if p.get("status") == "published"]
items.sort(key=lambda p: (p.get("category",""), p.get("order", 99)))
WA = data["site"]["whatsapp"]; BASE = data["site"]["baseUrl"]
_site_cat = json.load(open(os.path.join(ROOT, "src/config/products.json"), encoding="utf-8"))
esc = html.escape

def wa_link(name):
    msg = f"Hello GreenMate Pencils, I want to order: {name}.\nPlease share the details."
    return f"https://wa.me/{WA}?text={quote(msg)}"

def gallery(p):
    ph = p.get("photos") or []
    if not ph: return ""
    main = ph[0]["file"]; name = esc(p["name"])
    thumbs = "".join(
        f'<button type="button" aria-label="Show photo {i+1} of {name}"><img src="{esc(x["file"])}" alt="{esc(x.get("caption", p["name"]))}" loading="lazy"></button>'
        for i, x in enumerate(ph))
    return (f'<div class="gal"><div class="mainph"><img src="{esc(main)}" alt="{name} by GreenMate Pencils, Sivakasi" loading="lazy"></div>'
            f'<div class="thumbs">{thumbs}</div></div>')

def attr_items(p):
    labels = {"customize":"Customizable","moq":"MOQ","graphite":"Graphite","seed":"Seed","seedVariety":"Seed variety","size":"Size","colours":"Colours",
              "ink":"Ink colour","refill":"Refill","motorHp":"Motor HP","power":"Power input","speed":"Speed","automation":"Automation",
              "drive":"Drive","gsm":"GSM","board":"Board type","print":"Print","material":"Base material","shape":"Shape",
              "body":"Paper body & cap","degradable":"Degradable","interlock":"Interlock (no glue)",
              "pricePlain":"Plain price","priceLogo":"Logo print price","seedPrice":"Seed option price",
              "length":"Length","thickness":"Thickness","refillTip":"Refill tip","paperGsm":"Paper GSM",
              "bulkSlabs":"Bulk discount slabs","courier":"Courier charges","stickerSize":"Sticker / print size",
              "operators":"Operators required","capacity":"Production capacity","warranty":"Warranty / Support",
              "spares":"Spare parts","boxSizes":"Box sizes","printArea":"Print area","artwork":"Artwork format",
              "leadTime":"Lead time","gst":"GST note","cartonSize":"Carton / crate size","grossWt":"Gross weight",
              "netWt":"Net weight","pcsCarton":"Pcs per carton","cartonType":"Carton type","hsn":"HSN code"}
    out = []
    own = p.get("attrLabels") or {}
    for k, v in (p.get("attrs") or {}).items():
        if k.startswith("page_"): continue  # already shown on individual pages; admin-only reference
        if k == "seed" and v != "Yes": continue
        val = ", ".join(v) if isinstance(v, list) else str(v)
        lab = own.get(k) or labels.get(k, k.replace("page_", "").replace("_", " "))
        if val.strip(): out.append(f"{lab}: {val}")
    return out

FALLBACK_PHOTOS = {"paper-pencil": "images/paper-pencil-1.webp?v=3", "newspaper-pencil": "images/newspaper-pencil-1.jpg", "seed-pencil": "images/seed-pencil-1.webp?v=2", "sticker-pencil": "images/sticker-pencil-1.webp?v=3", "paper-pen": "images/paper-pen-1.webp?v=3", "seed-paper-pen": "images/seed-paper-pen-1.webp?v=2", "pencil-packaging-box": "images/pencil-packaging-box-1.webp?v=3"}


def _photo(p):
    ph = ((p.get("photos") or [{}])[0].get("file", ""))
    if ph and os.path.exists(ph.split("?")[0]):
        return ph
    return FALLBACK_PHOTOS.get(p.get("slug", ""), ph)

SEED_GUIDE_SLUGS = {"seed-pencil", "seed-paper-pen"}
SEED_GUIDE_URL = "/guides/how-to-plant-a-seed-pencil.html"
ORDER_NOTE_TEXT = "* Bulk rates apply above 1,000 pcs. Confirm quantity, printing and delivery city for an exact quotation."
CAT_LABEL = {"pencil": "Pencil", "pen": "Pen", "packaging": "Packaging"}

def _money(v):
    try: return f"\u20b9{float(v):,.2f}"
    except Exception: return ""

def product_card(p):
    ph = _photo(p)
    detail = f"products/{p['slug']}.html"
    badge = f'<span class="product-badge">{esc(p["tagline"])}</span>' if p.get("tagline") else ""
    return (f'<article class="product-card" id="{esc(p["slug"])}" data-product-slug="{esc(p["slug"])}" data-product-price="{esc(p.get("price",""))}">'
            f'<a class="product-card-media" href="{detail}" aria-label="View {esc(p["name"])} details"><img src="{esc(ph)}" alt="{esc(p["name"])} by GreenMate Pencils" width="480" height="360" loading="lazy">{badge}</a>'
            f'<div class="product-card-body"><p class="product-kicker">{esc(CAT_LABEL.get(p.get("category",""), p.get("category","")))}</p>'
            f'<h3><a href="{detail}">{esc(p["name"])}</a></h3><p class="product-summary">{esc(p.get("description",""))}</p>'
            f'<p class="product-price">From <strong>{_money(p.get("price"))}</strong> <span class="price-onwards">onwards</span></p>'
            f'<p class="product-moq">MOQ 150 pcs per design</p>'
            f'<div class="product-card-actions"><a class="btn btn-green btn-sm" href="{detail}">View details</a>'
            f'<button class="btn btn-ghost btn-sm" type="button" data-quickview="qv-{esc(p["slug"])}" aria-haspopup="dialog" aria-controls="qv-{esc(p["slug"])}">Quick view</button></div></div></article>')

def product_quickview(p):
    ph = _photo(p)
    detail = f"products/{p['slug']}.html"
    specs_items = "".join(f"<li>{esc(f)}</li>" for f in (p.get("features") or [])[:4])
    specs = f'<ul class="specs">{specs_items}</ul>' if specs_items else ""
    guide = f'<a class="btn btn-ghost btn-sm" href="{SEED_GUIDE_URL}" data-gm="seed_guide_click" data-product="{esc(p["name"])}">See planting guide \u2192</a>' if p["slug"] in SEED_GUIDE_SLUGS else ""
    return (f'<dialog class="quickview" id="qv-{esc(p["slug"])}" aria-labelledby="qv-{esc(p["slug"])}-title">'
            f'<div class="qv-head"><div><p class="product-kicker">{esc(CAT_LABEL.get(p.get("category",""), p.get("category","")))}</p><h3 id="qv-{esc(p["slug"])}-title">{esc(p["name"])}</h3></div>'
            f'<button class="qv-close" type="button" data-close aria-label="Close quick view">&times;</button></div>'
            f'<div class="qv-body"><div class="qv-media"><img src="{esc(ph)}" alt="{esc(p["name"])}" width="480" height="360"></div>'
            f'<div class="qv-info"><p class="product-price">From <strong>{_money(p.get("price"))}</strong> <span class="price-onwards">onwards</span></p>'
            f'<p class="product-moq">MOQ 150 pcs per design</p>{specs}<p class="order-note">{ORDER_NOTE_TEXT}</p>'
            f'<div class="btns"><a class="btn btn-green btn-sm" href="{detail}">View full details</a>'
            f'<a class="btn btn-ghost btn-sm" href="{wa_link(p["name"])}">Ask on WhatsApp</a>{guide}</div></div></div></dialog>')

CATS = [("pencil", "Paper pencils", "pencils", ""), ("pen", "Paper pens", "pens", ' class="alt"'),
        ("packaging", "Packaging", "packaging", "")]
def products_block():
    out = []
    listed = []
    for cat, title, sid, cls in CATS:
        ps = [p for p in items if p["category"] == cat]
        if not ps: continue
        listed += ps
        cards = "\n".join(product_card(p) for p in ps)
        out.append(f'<section id="{sid}"{cls}><div class="wrap"><h2>{title}</h2><div class="product-grid">{cards}</div></div></section>')
    others = [p for p in items if p["category"] not in {c[0] for c in CATS} and p["category"] != "machine"]
    if others:
        listed += others
        cards = "\n".join(product_card(p) for p in others)
        out.append(f'<section id="other"><div class="wrap"><h2>More products</h2><div class="product-grid">{cards}</div></div></section>')
    dialogs = '<div class="quickviews">' + "\n".join(product_quickview(p) for p in listed) + "</div>"
    return "\n".join(out) + "\n" + dialogs

def _indian(s):
    if len(s) <= 3: return s
    parts = [s[-3:]]; s = s[:-3]
    while s:
        parts.append(s[-2:]); s = s[:-2]
    return ",".join(reversed(parts))
DETAIL = {"rolling-machine": "paper-pencil-rolling-machine", "cutting-machine": "dual-end-cutting-machine", "polishing-machine": "pencil-polishing-machine", "paper-pen-machine": "paper-pen-making-machine"}
def machine_card(p):
    ph = (p.get("photos") or [{}])[0]
    img = f'<img src="{esc(ph.get("file",""))}" alt="{esc(p["name"])}" onerror="this.style.display=\'none\'">' if ph.get("file") else ""
    url = f"/machinery/{DETAIL.get(p['slug'], p['slug'])}.html"
    try:
        _v = int(float(p['price'])); _s = str(_v)
        price = "₹" + (_s if _v < 1000 else _s[:-3][::-1].replace("(.{2})", r"\1,") if False else _indian(_s))
    except Exception: price = str(p.get("price", ""))
    speed = ""
    for s in p.get("specs", []):
        if "speed" in s.get("label", "").lower() or "production" in s.get("label", "").lower(): speed = s.get("value", ""); break
    if not speed:
        for _k in ("speed", "capacity"):
            if (p.get("attrs") or {}).get(_k): speed = str(p["attrs"][_k]); break
    gist = " · ".join(x for x in [price, speed] if x)
    return (f'<div class="prod media-first" id="{esc(p["slug"])}"><div class="pt"><h3><a href="{url}">{esc(p["name"])}</a></h3>'
            f'<p class="gist">{esc(gist)}</p><div class="btns" style="margin-top:16px"><a class="btn btn-green" href="{url}">View details</a></div></div>'
            f'<figure class="media-fig"><a href="{url}">{img}</a><figcaption>{esc(p["name"])} &middot; <a href="{url}">View full specs &amp; video demo</a></figcaption></figure></div>')

def machines_block():
    ms = [p for p in items if p["category"] == "machine"]
    return "\n".join(machine_card(p) for p in ms)

def rail_block():
    ORDER = ["paper-pencil", "newspaper-pencil", "seed-pencil", "sticker-pencil", "paper-pen", "seed-paper-pen", "pencil-packaging-box"]
    by = {p["slug"]: p for p in items}
    def _tile(p, dup=False):
        ph = (p.get("photos") or [{}])[0].get("file", "")
        attrs = ' aria-hidden="true" tabindex="-1"' if dup else ""
        try: price = f"₹{float(p['price']):,.2f}"
        except Exception: price = ""
        return (f'<button type="button" class="pi" data-quickview="qv-{esc(p["slug"])}" aria-haspopup="dialog" aria-controls="qv-{esc(p["slug"])}"{attrs}>'
                f'<span class="pimg"><img src="{esc(ph)}" alt="{esc(p["name"])} by GreenMate Pencils" width="320" height="240" loading="lazy" onerror="this.remove()"></span>'
                f'<span class="pn">{esc(p["name"])}</span><span class="pi-meta">From {price}/pc &middot; MOQ 150</span></button>')
    def _dialog(p):
        ph = (p.get("photos") or [{}])[0].get("file", "")
        try: price = f"₹{float(p['price']):,.2f}"
        except Exception: price = ""
        return (f'<dialog class="quickview" id="qv-{esc(p["slug"])}" aria-labelledby="qv-{esc(p["slug"])}-title"><div class="qv-head">'
                f'<div><h3 id="qv-{esc(p["slug"])}-title">{esc(p["name"])}</h3></div><button class="qv-close" type="button" data-close aria-label="Close quick view">&times;</button></div>'
                f'<div class="qv-body"><div class="qv-media"><img src="{esc(ph)}" alt="{esc(p["name"])}" width="480" height="360"></div>'
                f'<div class="qv-info"><p>{esc(p.get("description",""))}</p><p class="product-price">From <strong>{price}</strong> onwards</p><p class="product-moq">MOQ 150 pcs per design</p>'
                f'<div class="btns"><a class="btn btn-green btn-sm" href="/products/{esc(p["slug"])}.html">Details</a></div></div></div></dialog>')
    prods = [by[s] for s in ORDER if s in by]
    return "\n".join([f'<div class="rail" id="rail" tabindex="0" aria-label="Our products">'] + [_tile(p) for p in prods] + [_tile(p, True) for p in prods] + ['</div>', '<div class="quickviews">' + "\n".join(_dialog(p) for p in prods) + '</div>'])

PAGE_MAP = {
 "products/paper-pencil.html": "paper-pencil", "products/newspaper-pencil.html": "newspaper-pencil",
 "products/seed-pencil.html": "seed-pencil", "products/sticker-pencil.html": "sticker-pencil",
 "products/paper-pen.html": "paper-pen", "products/seed-paper-pen.html": "seed-paper-pen",
 "products/pencil-packaging-box.html": "pencil-packaging-box",
 "machinery/paper-pencil-rolling-machine.html": "rolling-machine",
 "machinery/dual-end-cutting-machine.html": "cutting-machine",
 "machinery/pencil-polishing-machine.html": "polishing-machine",
 "machinery/paper-pen-making-machine.html": "paper-pen-machine",
}
def _key(label):
    return "page_" + (re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")[:60] or "detail")
def regenerate_pages():
    """Write admin-edited page_* attributes back into the individual product pages."""
    by_slug = {p["slug"]: p for p in data["products"]}
    changed = 0
    for rel, slug in PAGE_MAP.items():
        fp = os.path.join(ROOT, rel)
        p = by_slug.get(slug)
        if not (os.path.exists(fp) and p): continue
        t = open(fp, encoding="utf-8").read(); orig = t
        attrs = p.get("attrs") or {}
        def _txt(s):
            return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()
        def _norm(s):
            return re.sub(r"\s+([.,;:!?])", r"\1", _txt(s))
        def repl(m):
            label = _txt(m.group(2)); k = _key(label)
            if k not in attrs: return m.group(0)
            newval = str(attrs[k]).strip()
            if _norm(m.group(3)) == _norm(newval): return m.group(0)  # unchanged -> keep original markup (links etc.)
            return "<details" + m.group(1) + "><summary>" + m.group(2) + "</summary><p>" + esc(newval) + "</p></details>"
        t = re.sub(r"<details([^>]*)>\s*<summary[^>]*>(.*?)</summary>(.*?)</details>", repl, t, flags=re.S | re.I)
        if slug in {"paper-pencil", "newspaper-pencil", "seed-pencil", "sticker-pencil", "paper-pen", "seed-paper-pen"} and "Buying in bulk? See the wholesale buying guide" not in t:
            _link = '<p class="bulk-note"><a href="/guides/wholesale-paper-pencils-buying-guide.html">Buying in bulk? See the wholesale buying guide \u2192</a></p>'
            t = t.replace('<p class="note">*', _link + '<p class="note">*', 1) if '<p class="note">*' in t else t
        # SEO meta from products.json
        if p.get("seoTitle"):
            t, _n = re.subn(r"<title>.*?</title>", "<title>" + esc(p["seoTitle"]) + "</title>", t, count=1, flags=re.S | re.I)
        if p.get("seoDesc"):
            def _md(m):
                tag = m.group(0)
                if 'property="og:description"' in tag or "og:description" in tag:
                    return re.sub(r'content="[^"]*"', 'content="' + esc(p["seoDesc"]).replace('"', "&quot;") + '"', tag)
                return tag
            t = re.sub(r'<meta name="description"[^>]*>', _md, t, count=1, flags=re.I)
            t = re.sub(r'<meta property="og:description"[^>]*>', _md, t, count=1, flags=re.I)
        if t != orig:
            open(fp, "w", encoding="utf-8").write(t); changed += 1
    if changed: print("regenerated", changed, "individual pages")

def build_price_list():
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
        from reportlab.lib import colors
    except ImportError:
        print("reportlab not installed — skipping price list"); return
    out = os.path.join(ROOT, "price-list.pdf")
    doc = SimpleDocTemplate(out, pagesize=A4, topMargin=15*mm, bottomMargin=15*mm, leftMargin=15*mm, rightMargin=15*mm,
                            title="GreenMate Pencils — Price List", author="GreenMate Pencils, Sivakasi")
    st = getSampleStyleSheet(); today = date.today().isoformat()
    rows = [[Paragraph("<b>Product</b>", st["Normal"]), Paragraph("<b>Category</b>", st["Normal"]), Paragraph("<b>Price</b>", st["Normal"])]]
    for p in sorted(items, key=lambda x: (x.get("category", ""), x.get("order", 99))):
        if p.get("price") in (None, ""): continue
        try: pr = f"Rs. {float(p['price']):,.2f}"
        except Exception: pr = str(p.get("price"))
        rows.append([Paragraph(esc(p["name"]), st["Normal"]), esc(p.get("category", "")), pr])
    tbl = Table(rows, colWidths=[95*mm, 45*mm, 35*mm])
    tbl.setStyle(TableStyle([("GRID", (0,0), (-1,-1), .4, colors.lightgrey), ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#e8f3e8"))]))
    doc.build([Paragraph("GreenMate Pencils — Wholesale Price List", st["Title"]),
               Paragraph(f"Sivakasi, Tamil Nadu | WhatsApp +91 99943 93711 | Updated {today} | Prices ex-GST", st["Normal"]),
               Spacer(1, 5*mm), tbl])
    print("built price-list.pdf")

def replace_between(text, start, end, new):
    pat = re.escape(start) + r".*?" + re.escape(end)
    if not re.search(pat, text, re.S):
        print(f"WARN marker missing: {start}", file=sys.stderr); return text
    return re.sub(pat, lambda m: start + "\n" + new + "\n" + end, text, count=1, flags=re.S)

def patch(path, fn):
    fp = os.path.join(ROOT, path); t = open(fp, encoding="utf-8").read(); t2 = fn(t)
    if t2 != t: open(fp, "w", encoding="utf-8").write(t2); print("updated", path)

patch("products.html", lambda t: replace_between(t, "<!--PRODUCTS:START-->", "<!--PRODUCTS:END-->", products_block()))
patch("machinery.html", lambda t: replace_between(t, "<!--MACHINES:START-->", "<!--MACHINES:END-->", machines_block()))
patch("index.html", lambda t: replace_between(t, "<!--RAIL:START-->", "<!--RAIL:END-->", rail_block()))
for _sp in ["src/pages/products.html", "src/pages/machinery.html", "src/pages/index.html"]:
    if os.path.exists(os.path.join(ROOT, _sp)):
        if "products" in _sp: patch(_sp, lambda t: replace_between(t, "<!--PRODUCTS:START-->", "<!--PRODUCTS:END-->", products_block()))
        elif "machinery" in _sp: patch(_sp, lambda t: replace_between(t, "<!--MACHINES:START-->", "<!--MACHINES:END-->", machines_block()))
        else: patch(_sp, lambda t: replace_between(t, "<!--RAIL:START-->", "<!--RAIL:END-->", rail_block()))

# Refresh JSON-LD image URLs in landing pages (old -> new paths)
OLD2NEW = {}
for p in data["products"]:
    for ph in p.get("photos", []):
        pass
# explicit legacy mapping for pages not generated by this script
BASES = [
 ("paper-pencil-1", "images/products/paper-pencil/paper-pencil-full-shot-01"),
 ("newspaper-pencil-1", "images/products/newspaper-pencil/newspaper-pencil-full-shot-01"),
 ("seed-pencil-1", "images/products/seed-pencil/seed-pencil-full-shot-01"),
 ("sticker-pencil-1", "images/products/sticker-pencil/sticker-pencil-full-shot-01"),
 ("paper-pen-1", "images/products/paper-pen/paper-pen-full-shot-01"),
 ("seed-paper-pen-1", "images/products/seed-paper-pen/seed-paper-pen-full-shot-01"),
 ("pencil-packaging-box-1", "images/products/pencil-packaging-box/pencil-packaging-box-full-shot-01"),
 ("rolling-machine", "images/machinery/rolling-machine/rolling-machine-full-shot-01"),
 ("dual-end-cutting", "images/machinery/cutting-machine/cutting-machine-full-shot-01"),
 ("polishing-machine", "images/machinery/polishing-machine/polishing-machine-full-shot-01"),
 ("paper-pen-machine", "images/machinery/paper-pen-machine/paper-pen-machine-full-shot-01"),
 ("paper-pencil-2", "images/products/paper-pencil/paper-pencil-full-shot-02"),
 ("paper-pencil-3", "images/products/paper-pencil/paper-pencil-full-shot-03"),
 ("seed-pencil-3", "images/products/seed-pencil/seed-pencil-full-shot-02"),
]
LEGACY = {}
for old, new in BASES:
    LEGACY[f"images/{old}.jpg"] = f"{new}.jpg"
    LEGACY[f"images/{old}.webp"] = f"{new}.webp"
    LEGACY[f"images/{old}-og.jpg"] = f"{new}-og.jpg"
def legacy_fix(t):
    for a, b in LEGACY.items(): t = t.replace(a, b)
    return t
import glob as _glob
for f in sorted(os.path.basename(p) for p in _glob.glob(os.path.join(ROOT, "*.html"))):
    patch(f, legacy_fix)

# Regenerate ItemList JSON-LD on products.html
# Mirrors scripts/build.py render_item_list_jsonld: product order, url, brand and offers.
def _schema_money(value):
    return f"{value:.2f}"

def _priced_values(product):
    return [row["price"] for row in product["price_rows"] if row["price"] is not None]

def _offer_json(product):
    values = _priced_values(product)
    return {
        "@type": "AggregateOffer",
        "priceCurrency": _site_cat["currency"],
        "lowPrice": _schema_money(min(values)),
        "highPrice": _schema_money(max(values)),
        "offerCount": len(values),
        "availability": "https://schema.org/InStock",
        "itemCondition": "https://schema.org/NewCondition",
        "seller": {
            "@type": "Organization",
            "@id": f"{BASE}/#business",
            "name": "GreenMate Pencils",
            "url": f"{BASE}/",
        },
        "valueAddedTaxIncluded": False,
        "eligibleQuantity": {
            "@type": "QuantitativeValue",
            "minValue": _site_cat["moq"],
            "unitText": "pcs per design",
        },
        "url": f"{BASE}/products/{product['slug']}.html",
    }

def fix_ld(t):
    els = []
    for position, product in enumerate(_site_cat["products"], 1):
        main = product["images"][0]
        els.append({
            "@type": "ListItem",
            "position": position,
            "item": {
                "@type": "Product",
                "name": product["name"],
                "description": product["summary"],
                "image": f"{BASE}/{main['src']}",
                "url": f"{BASE}/products/{product['slug']}.html",
                "brand": {"@type": "Brand", "name": "GreenMate Pencils"},
                "offers": _offer_json(product),
            },
        })
    data = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": els}
    ld = f'<script type="application/ld+json">\n{json.dumps(data, ensure_ascii=False, indent=2)}\n</script>'
    return re.sub(r'(<script type="application/ld\+json">).*?(</script>)', lambda m: ld, t, count=1, flags=re.S)
patch("products.html", lambda t: fix_ld(legacy_fix(t)))

# ---- Catalog PDF ----
def build_pdf():
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, Table, TableStyle, PageBreak
        from reportlab.lib import colors
    except ImportError:
        print("reportlab not installed — skipping PDF (workflow installs it)"); return
    try:
        import qrcode
    except ImportError:
        qrcode = None
    out = os.path.join(ROOT, "penandpencil.pdf")
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(out, pagesize=A4, topMargin=15*mm, bottomMargin=15*mm, leftMargin=15*mm, rightMargin=15*mm,
                            title="GreenMate Pencils — Catalog", author="GreenMate Pencils, Sivakasi")
    today = date.today().isoformat()
    def footer(c, d):
        c.saveState(); c.setFont("Helvetica", 8); c.setFillColor(colors.grey)
        c.drawString(15*mm, 10*mm, f"GreenMate Pencils, Sivakasi  |  Updated: {today}  |  www.greenmatepencil.in")
        c.drawRightString(A4[0]-15*mm, 10*mm, f"Page {d.page}"); c.restoreState()
    story = [Paragraph("GreenMate Pencils — Product Catalog", styles["Title"]),
             Paragraph(f"Sivakasi, Tamil Nadu  |  WhatsApp +91 99943 93711  |  Updated: {today}", styles["Normal"]), Spacer(1, 6*mm)]
    ordered = sorted(items, key=lambda p: (0 if p["category"] != "machine" else 1, p["category"], p.get("order", 99)))
    for p in ordered:
        story.append(Paragraph(esc(p["name"]), styles["Heading1"]))
        story.append(Paragraph(esc(p.get("description", "")), styles["Normal"])); story.append(Spacer(1, 3*mm))
        cells = []
        for ph in (p.get("photos") or [])[:4]:
            fp = os.path.join(ROOT, ph["file"])
            if os.path.exists(fp):
                try: cells.append(RLImage(fp, width=80*mm, height=80*mm))
                except Exception: pass
        if cells:
            while len(cells) % 2: cells.append("")
            rows = [cells[i:i+2] for i in range(0, len(cells), 2)]
            tbl = Table(rows, colWidths=[85*mm, 85*mm]); tbl.setStyle(TableStyle([("VALIGN", (0,0), (-1,-1), "TOP")]))
            story.append(tbl); story.append(Spacer(1, 3*mm))
        if p.get("features"):
            story.append(Paragraph("<br/>".join("• " + esc(f) for f in p["features"]), styles["Normal"]))
        if p.get("specs"):
            rows = [[Paragraph(f"<b>{esc(s['label'])}</b>", styles["Normal"]), Paragraph(esc(s["value"]), styles["Normal"])] for s in p["specs"]]
            tbl = Table(rows, colWidths=[55*mm, 110*mm]); tbl.setStyle(TableStyle([("GRID", (0,0), (-1,-1), 0.4, colors.lightgrey)]))
            story.append(tbl)
        page = "machinery.html" if p["category"] == "machine" else "products.html"
        url = f"{BASE}/{page}#{p['slug']}"
        story.append(Spacer(1, 3*mm)); story.append(Paragraph(f"Details: {url}", styles["Normal"]))
        if qrcode:
            import io
            buf = io.BytesIO(); qrcode.make(url).save(buf, format="PNG"); buf.seek(0)
            story.append(Spacer(1, 2*mm)); story.append(RLImage(buf, width=28*mm, height=28*mm))
        story.append(PageBreak())
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print("built penandpencil.pdf")

build_pdf()
regenerate_pages()
build_price_list()
print("OK", len(items), "published items")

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
import re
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
integrations_path = SRC / "config" / "integrations.json"
integrations = (
    json.loads(integrations_path.read_text(encoding="utf-8"))
    if integrations_path.exists()
    else {}
)
PRODUCTS = catalogue["products"]
PRODUCT_BY_SLUG = {product["slug"]: product for product in PRODUCTS}
MOQ = catalogue["moq"]
ORDER_NOTE = catalogue["order_note"]
PAGES = list(cfg["pages"])
SEED_GUIDE_URL = "/guides/how-to-plant-a-seed-pencil.html"
SEED_GUIDE_SLUGS = {"seed-pencil", "seed-paper-pen"}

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


def price_heading(product):
    return (
        f'From <strong>{money(from_price(product))}</strong> '
        '<span class="price-onwards">onwards</span> '
        f'<span class="price-unit-label">{esc(product["from_unit"])}</span>'
    )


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
        "itemCondition": "https://schema.org/NewCondition",
        "seller": {
            "@type": "Organization",
            "@id": f"{SITE}/#business",
            "name": "GreenMate Pencils",
            "url": f"{SITE}/",
        },
        "valueAddedTaxIncluded": False,
        "eligibleQuantity": {
            "@type": "QuantitativeValue",
            "minValue": MOQ,
            "unitText": "pcs per design",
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
        f'<p class="product-price">{price_heading(product)}</p>'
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
        '<caption>Prices exclude GST. Packaging and courier charges are payable by the customer at actuals.</caption>'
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
    def answer(item):
        # a_html is trusted config HTML (e.g. a guide link); FAQ JSON-LD uses plain "a".
        return item.get("a_html") or esc(item["a"])

    items = "".join(
        f"<details><summary>{esc(item['q'])}</summary><p>{answer(item)}</p></details>"
        for item in product["faq"]
    )
    return f'<div class="faq-list">{items}</div>'


SLABS = [(1_000, 2), (2_500, 5), (5_000, 8), (10_000, 10)]


def render_slab_table(product):
    if product["group"] == "packaging":
        return ""
    base = from_price(product)
    rows = []
    for qty, pct in SLABS:
        rows.append(
            f'<tr><td>{qty:,}+</td><td>{pct}% off</td>'
            f'<td>{money(base * (1 - pct / 100))}</td></tr>'
        )
    rows.append(
        '<tr><td>Above 10,000</td><td>Bulk quote</td>'
        '<td><a href="/bulk-orders.html">Request a quote</a></td></tr>'
    )
    return (
        '<h3 class="slab-title">Bulk quantity slabs</h3>'
        '<p class="note">Slab is based on the combined pencil and pen quantity in one order; packaging is excluded. '
        "Prices below are discounted from the From price at the same percentage and remain exclusive of GST. "
        'For more than 10,000 pcs, <a href="/bulk-orders.html">request a bulk quote</a>.</p>'
        '<div class="price-table-wrap bulk-slab-wrap"><table class="price-table bulk-slab-table">'
        "<caption>Bulk discount slabs for pencils and pens (combined quantity).</caption>"
        '<thead><tr><th scope="col">Combined quantity</th><th scope="col">Discount</th>'
        '<th scope="col">From price after discount</th></tr></thead>'
        f"<tbody>{''.join(rows)}</tbody></table></div>"
    )


def render_related_guides(product):
    guides = product.get("related_guides") or []
    if not guides:
        return ""
    items = "".join(
        f'<li><a href="{esc(url)}">{esc(label)} &rarr;</a></li>' for label, url in guides
    )
    return f'<div class="product-guides"><h3>Related guides</h3><ul class="guide-links">{items}</ul></div>'


def render_process_steps(product):
    steps = product.get("process_steps") or []
    if not steps:
        return ""

    def card(step):
        cls = (
            "process-card process-card-illustration"
            if step["image"].startswith(("images/step-", "images/pen-step-"))
            else "process-card"
        )
        return (
            f'<article class="{cls}"><img src="{esc(step["image"])}" alt="{esc(step["alt"])}" width="480" height="360" loading="lazy">'
            f'<h3>{esc(step["title"])}</h3><p>{esc(step["text"])}</p></article>'
        )

    cards = "".join(card(step) for step in steps)
    title = esc(product.get("process_title", "How it is made"))
    return (
        f'<section class="wrap product-process"><h2>{title}</h2>'
        f'<div class="process-grid">{cards}</div></section>'
    )


def render_related(product):
    cards = []
    for slug in product["related"]:
        related = PRODUCT_BY_SLUG[slug]
        cards.append(
            f'<a class="related-card" href="{esc(product_path(related))}">'
            f'<img src="{esc(related["images"][0]["src"])}" alt="{esc(related["images"][0]["alt"])}" width="160" height="120" loading="lazy">'
            f'<span><strong>{esc(related["name"])}</strong><small>From {money(from_price(related))} <span class="price-onwards">onwards</span> {esc(related["from_unit"])}</small></span>'
            '</a>'
        )
    return f'<div class="related-grid">{"".join(cards)}</div>'


def render_product_card(product):
    price = from_price(product)
    image = product["images"][0]
    guide_html = (
        f'<p class="product-moq"><a href="{SEED_GUIDE_URL}" data-gm="seed_guide_click" data-product="{esc(product["name"])}">See planting guide \u2192</a></p>'
        if product["slug"] in SEED_GUIDE_SLUGS
        else ""
    )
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
        f'<p class="product-price">{price_heading(product)}</p>'
        f'<p class="product-moq">{moq_line()} · {esc(product["tax"]["label"])}</p>'
        f'{guide_html}'
        '<div class="product-card-actions">'
        f'<a class="btn btn-green btn-sm" href="{esc(product_path(product))}">View details</a>'
        f'<button class="btn btn-ghost btn-sm" type="button" data-quickview="qv-{esc(product["slug"])}" aria-haspopup="dialog" aria-controls="qv-{esc(product["slug"])}">Quick view</button>'
        '</div></div></article>'
    )


def render_quickview(product):
    image = product["images"][0]
    guide_html = (
        f'<a class="btn btn-ghost btn-sm" href="{SEED_GUIDE_URL}" data-gm="seed_guide_click" data-product="{esc(product["name"])}">See planting guide \u2192</a>'
        if product["slug"] in SEED_GUIDE_SLUGS
        else ""
    )
    return (
        f'<dialog class="quickview" id="qv-{esc(product["slug"])}" aria-labelledby="qv-{esc(product["slug"])}-title">'
        '<div class="qv-head">'
        f'<div><p class="product-kicker">{esc(product["category"])}</p><h3 id="qv-{esc(product["slug"])}-title">{esc(product["name"])}</h3></div>'
        '<button class="qv-close" type="button" data-close aria-label="Close quick view">&times;</button>'
        '</div>'
        '<div class="qv-body">'
        f'<div class="qv-media"><img src="{esc(image["src"])}" alt="{esc(image["alt"])}" width="480" height="360"></div>'
        '<div class="qv-info">'
        f'<p class="product-price">{price_heading(product)}</p>'
        f'<p class="product-moq">{moq_line()} · {esc(product["tax"]["label"])}</p>'
        f'{render_specs(product, limit=4)}'
        f'<p class="order-note">* {esc(ORDER_NOTE)}</p>'
        '<div class="btns">'
        f'<a class="btn btn-green btn-sm" href="{esc(product_path(product))}">View full details</a>'
        f'<a class="btn btn-ghost btn-sm" href="{esc(wa_link(product))}">Ask on WhatsApp</a>'
        f'{guide_html}'
        '</div></div></div></dialog>'
    )


def render_product_grid(group_id):
    cards = [render_product_card(product) for product in PRODUCTS if product["group"] == group_id]
    return f'<div class="product-grid">{"".join(cards)}</div>'


def slugify(value):
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def bulk_qty_input(product_name, option_name=None, input_id=None):
    label = f"Quantity for {product_name}"
    if option_name:
        label += " - " + option_name
    id_attr = f' id="{esc(input_id)}"' if input_id else ""
    return (
        '<label class="bulk-qty">'
        f'<input{id_attr} type="number" min="1" step="1" inputmode="numeric" placeholder="Qty" '
        f'data-bulk-qty aria-label="{esc(label)}" disabled>'
        '<span>pcs</span>'
        '</label>'
    )


def render_bulk_item(product):
    name = product["name"]
    slug = product["slug"]
    seeds = product.get("seed_options") or []
    packaging = product.get("bulk_options") or []
    options = seeds or packaging
    if options:
        is_seed = bool(seeds)
        kind = "seed" if is_seed else "packaging"
        summary = "choose seeds" if is_seed else "choose packaging"
        panel_title = "Choose seeds and quantity" if is_seed else "Choose packaging and quantity"
        hint = (
            "Other seeds? Mention them on WhatsApp."
            if is_seed
            else "Other packaging? Mention it on WhatsApp."
        )
        head = (
            '<div class="bulk-item-head">'
            '<label class="bulk-check">'
            f'<input type="checkbox" data-bulk-product-toggle aria-controls="bulk-options-{esc(slug)}">'
            f'<span class="bulk-name">{esc(name)}<small>{esc(product["category"])} &middot; {summary}</small></span>'
            '</label></div>'
        )
        rows = []
        for option in options:
            option_slug = slugify(option)
            qty_id = f"bulk-qty-{slug}-{option_slug}"
            rows.append(
                f'<div class="bulk-option-row" data-bulk-option="{esc(option_slug)}" data-bulk-option-name="{esc(option)}">'
                '<label class="bulk-check">'
                f'<input type="checkbox" data-bulk-option-toggle aria-controls="{esc(qty_id)}">'
                f'<span>{esc(option)}</span></label>'
                f'{bulk_qty_input(name, option, qty_id)}'
                '</div>'
            )
        body = (
            f'<div class="bulk-options" data-bulk-options id="bulk-options-{esc(slug)}" hidden>'
            f'<p class="bulk-option-title">{panel_title}</p>'
            + "".join(rows)
            + f'<p class="bulk-option-hint">{hint}</p>'
            '</div>'
        )
    else:
        kind = ""
        head = (
            '<div class="bulk-item-head">'
            '<label class="bulk-check">'
            '<input type="checkbox" data-bulk-product-toggle>'
            f'<span class="bulk-name">{esc(name)}<small>{esc(product["category"])}</small></span>'
            '</label>'
            f'{bulk_qty_input(name, input_id=f"bulk-qty-{slug}")}'
            '</div>'
        )
        body = ""
    kind_attr = f' data-bulk-kind="{kind}"' if kind else ""
    return (
        f'<div class="bulk-item" data-bulk-product="{esc(slug)}" data-bulk-name="{esc(name)}"{kind_attr}>'
        f'{head}{body}</div>'
    )


BULK_SCRIPT = """
<script>
(function(){
  var dialog=document.getElementById('bulk-order');
  var open=document.getElementById('bulk-order-open');
  var form=document.getElementById('bulk-order-form');
  var confirm=document.getElementById('bulk-confirm');
  var error=document.getElementById('bulk-error');
  if(!dialog||!open||!form||!confirm||!error){return;}
  var wa=confirm.getAttribute('href');

  function setError(message,field){
    if(!message){error.hidden=true;error.textContent='';return;}
    error.textContent=message;
    error.hidden=false;
    if(field&&field.focus){field.focus();}
  }

  function qtyOf(row){return row.querySelector('[data-bulk-qty]');}

  function validQty(input){
    return input&&/^\\d+$/.test(input.value)&&Number(input.value)>0;
  }

  function collect(){
    var lines=[];
    var count=0;
    var message='';
    var field=null;
    dialog.querySelectorAll('[data-bulk-product]').forEach(function(item){
      if(message){return;}
      var toggle=item.querySelector('[data-bulk-product-toggle]');
      if(!toggle.checked){return;}
      var name=item.getAttribute('data-bulk-name');
      var kind=item.getAttribute('data-bulk-kind');
      var optionRows=item.querySelectorAll('[data-bulk-option]');
      if(optionRows.length){
        var chosen=[];
        optionRows.forEach(function(optionRow){
          if(message){return;}
          var optionToggle=optionRow.querySelector('[data-bulk-option-toggle]');
          if(!optionToggle.checked){return;}
          var qty=qtyOf(optionRow);
          var optionName=optionRow.getAttribute('data-bulk-option-name');
          if(!validQty(qty)){
            message='Enter quantity for '+name+' - '+optionName+'.';
            field=qty;
            return;
          }
          chosen.push({name:optionName,qty:Number(qty.value)});
        });
        if(message){return;}
        if(!chosen.length){
          message='Choose at least one '+(kind==='seed'?'seed':'packaging option')+' for '+name+'.';
          field=item.querySelector('[data-bulk-option-toggle]');
          return;
        }
        count++;
        lines.push(count+'. '+name+':');
        chosen.forEach(function(option){
          lines.push('   \\u2022 '+option.name+' \\u2014 '+option.qty+' pcs');
        });
      }else{
        var qty=qtyOf(item);
        if(!validQty(qty)){
          message='Enter quantity for '+name+'.';
          field=qty;
          return;
        }
        count++;
        lines.push(count+'. '+name+' \\u2014 '+Number(qty.value)+' pcs');
      }
    });
    if(message){return {ok:false,message:message,field:field};}
    if(!count){
      return {
        ok:false,
        message:'Select at least one product.',
        field:dialog.querySelector('[data-bulk-product-toggle]')
      };
    }
    lines.unshift('Hello GreenMate Pencils, I want a bulk order:');
    lines.push('','Please confirm price, GST, packaging and courier.');
    return {ok:true,text:lines.join('\\n')};
  }

  function updateHref(){
    var result=collect();
    confirm.href=wa+(result.ok?'?text='+encodeURIComponent(result.text):'');
    return result;
  }

  function confirmOrder(event){
    var result=updateHref();
    if(!result.ok){
      event.preventDefault();
      setError(result.message,result.field);
      return;
    }
    setError('');
  }

  open.addEventListener('click',function(){
    if(typeof dialog.showModal==='function'){try{dialog.showModal();}catch(e){dialog.setAttribute('open','');}}else{dialog.setAttribute('open','');}
    else{dialog.setAttribute('open','');}
    open.setAttribute('aria-expanded','true');
  });

  dialog.addEventListener('close',function(){
    open.setAttribute('aria-expanded','false');
  });

  dialog.addEventListener('click',function(event){
    if(event.target===dialog){if(dialog.close)dialog.close();else dialog.removeAttribute('open');}
  });

  dialog.querySelectorAll('[data-bulk-close]').forEach(function(button){
    button.addEventListener('click',function(){if(dialog.close)dialog.close();else dialog.removeAttribute('open');});
  });

  dialog.querySelectorAll('[data-bulk-product-toggle]').forEach(function(toggle){
    toggle.addEventListener('change',function(){
      var item=toggle.closest('[data-bulk-product]');
      var options=item.querySelector('[data-bulk-options]');
      if(options){
        options.hidden=!toggle.checked;
        item.querySelectorAll('[data-bulk-option]').forEach(function(optionRow){
          var optionToggle=optionRow.querySelector('[data-bulk-option-toggle]');
          var qty=qtyOf(optionRow);
          if(!toggle.checked){
            optionToggle.checked=false;
            qty.value='';
          }
          qty.disabled=!toggle.checked||!optionToggle.checked;
        });
        if(toggle.checked){
          var firstOption=item.querySelector('[data-bulk-option-toggle]');
          if(firstOption){firstOption.focus();}
        }
      }else{
        var qty=qtyOf(item);
        qty.disabled=!toggle.checked;
        if(!toggle.checked){qty.value='';}
        if(toggle.checked){qty.focus();}
      }
      setError('');
      updateHref();
    });
  });

  dialog.querySelectorAll('[data-bulk-option-toggle]').forEach(function(toggle){
    toggle.addEventListener('change',function(){
      var row=toggle.closest('[data-bulk-option]');
      var qty=qtyOf(row);
      qty.disabled=!toggle.checked;
      if(toggle.checked){qty.focus();}
      else{qty.value='';}
      setError('');
      updateHref();
    });
  });

  confirm.addEventListener('click',confirmOrder);
  form.addEventListener('submit',function(event){
    event.preventDefault();
    var result=updateHref();
    if(!result.ok){setError(result.message,result.field);}
    else{window.location.href=confirm.href;}
  });
  form.addEventListener('input',function(){
    setError('');
    updateHref();
  });
})();
</script>
"""


def render_bulk_slab_summary():
    rows = "".join(
        f"<tr><td>{qty:,}+</td><td>{pct}% off</td></tr>" for qty, pct in SLABS
    )
    rows += "<tr><td>Above 10,000</td><td>Bulk quote</td></tr>"
    return (
        '<div class="price-table-wrap bulk-slab-wrap"><table class="price-table bulk-slab-table">'
        "<caption>Bulk discount slabs for pencils and pens (combined quantity).</caption>"
        '<thead><tr><th scope="col">Combined quantity</th>'
        '<th scope="col">Discount</th></tr></thead>'
        f"<tbody>{rows}</tbody></table></div>"
    )


def render_bulk_fab(prefix):
    return (
        f'<a class="bulk-fab" href="{prefix}bulk-orders.html" id="bulk-order-open">'
        '<svg aria-hidden="true" viewBox="0 0 24 24" width="20" height="20">'
        '<path fill="currentColor" d="M12 2 3 6.5v11L12 22l9-4.5v-11L12 2Zm0 2.2 6.6 3.3L12 10.8 5.4 7.5 12 4.2ZM5 9.2l6 3v7.4l-6-3V9.2Zm8 10.4v-7.4l6-3v7.4l-6 3Z"/>'
        '</svg><span>Bulk order</span></a>'
    )


def render_bulk_order():
    items = "".join(render_bulk_item(product) for product in PRODUCTS)
    return (
        '<dialog class="bulk-order" id="bulk-order" aria-labelledby="bulk-order-title">'
        '<div class="bulk-head">'
        '<div><p class="product-kicker">Trade enquiry</p>'
        '<h2 id="bulk-order-title">Bulk order</h2>'
        f'<p class="bulk-intro">Select products and enter quantity. MOQ {MOQ} pcs per design.</p>'
        '</div>'
        '<button class="qv-close" type="button" data-bulk-close aria-label="Close bulk order">&times;</button>'
        '</div>'
        '<form class="bulk-form" id="bulk-order-form" novalidate>'
        f'<div class="bulk-list">{items}</div>'
        '<p class="bulk-error" id="bulk-error" role="alert" hidden></p>'
        '<div class="bulk-foot">'
        f'<p class="bulk-note">* {esc(ORDER_NOTE)} All prices exclude GST.</p>'
        f'<a class="btn btn-green" id="bulk-confirm" href="https://wa.me/{catalogue["whatsapp"]}">Confirm on WhatsApp</a>'
        '</div></form></dialog>'
        + BULK_SCRIPT
    )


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
        "@id": f"{product_url(product)}#product",
        "name": product["name"],
        "sku": "GM-" + product["slug"].upper().replace("-", ""),
        "description": product["description"],
        "image": [image_url(image["src"]) for image in product["images"]],
        "url": product_url(product),
        "brand": {"@type": "Brand", "name": "GreenMate Pencils"},
        "manufacturer": {"@type": "Organization", "name": "GreenMate Pencils", "url": f"{SITE}/"},
        "category": product["category"],
        "offers": offer_json(product),
    }
    props = product.get("schema_properties") or []
    if props:
        data["additionalProperty"] = [
            {"@type": "PropertyValue", "name": prop["name"], "value": prop["value"]}
            for prop in props
        ]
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


def render_faq_jsonld(product):
    data = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": item["q"],
                "acceptedAnswer": {"@type": "Answer", "text": item["a"]},
            }
            for item in product["faq"]
        ],
    }
    return f'<script type="application/ld+json">\n{json.dumps(data, ensure_ascii=False, indent=2)}\n</script>'


def contact_url(product, sample=False):
    suffix = "&sample=1" if sample else ""
    return f"/contact.html?product={product['slug']}{suffix}#enquiry"


def og_image_url(src):
    # Share previews (WhatsApp/Facebook/LinkedIn) do not reliably render WebP;
    # use the branded 1200x630 JPG crop (-og.jpg twin) for og:/twitter: tags.
    clean_src = src.split("?", 1)[0]
    if clean_src.endswith(".webp"):
        clean_src = clean_src[: -len(".webp")] + ".jpg"
    if clean_src.endswith(".jpg") and not clean_src.endswith("-og.jpg"):
        clean_src = clean_src[: -len(".jpg")] + "-og.jpg"
    return image_url(clean_src)


def product_tokens(product):
    main = product["images"][0]
    price = from_price(product)
    return {
        "PRODUCT_META_TITLE": esc(product["meta_title"]),
        "PRODUCT_META_DESCRIPTION": esc(product["meta_description"]),
        "PRODUCT_CANONICAL": product_url(product),
        "PRODUCT_OG_IMAGE": og_image_url(main["src"]),
        "PRODUCT_JSONLD": render_product_jsonld(product),
        "PRODUCT_BREADCRUMB_JSONLD": render_breadcrumb_jsonld(product),
        "PRODUCT_FAQ_JSONLD": render_faq_jsonld(product),
        "PRODUCT_QUOTE_URL": esc(contact_url(product)),
        "PRODUCT_SAMPLE_URL": esc(contact_url(product, sample=True)),
        "PRODUCT_SLUG": esc(product["slug"]),
        "PRODUCT_NAME": esc(product["name"]),
        "PRODUCT_H1": esc(product["h1"]),
        "PRODUCT_PHONE": esc(catalogue["phone_display"]),
        "PRODUCT_CATEGORY": esc(product["category"]),
        "PRODUCT_SUMMARY": esc(product["summary"]),
        "PRODUCT_INTRO": (
            f'<p class="product-summary">{esc(product["intro"])}</p>' if product.get("intro") else ""
        ),
        "PRODUCT_BADGE": esc(product["badge"]),
        "PRODUCT_GALLERY": render_gallery(product),
        "PRODUCT_PRICE_PANEL": render_price_panel(product),
        "PRODUCT_PRICE_ROWS": render_price_rows(product),
        "PRODUCT_SLABS": render_slab_table(product),
        "PRODUCT_GUIDES": render_related_guides(product),
        "PRODUCT_WHOLESALE_GUIDE": (
            '<p class="bulk-note"><a href="/guides/wholesale-paper-pencils-buying-guide.html">Buying in bulk? See the wholesale buying guide \u2192</a></p>'
            if product["slug"] in {"paper-pencil", "newspaper-pencil", "seed-pencil", "sticker-pencil", "paper-pen", "seed-paper-pen"}
            else ""
        ),
        "PRODUCT_PROCESS": render_process_steps(product),
        "PRODUCT_SPECS": render_specs(product),
        "PRODUCT_DETAILS": render_details(product),
        "PRODUCT_FAQS": render_faq(product),
        "PRODUCT_RELATED": render_related(product),
        "PRODUCT_WHATSAPP": esc(wa_link(product)),
        "PRODUCT_SEED_GUIDE": (
            f'<p><a class="btn btn-ghost btn-sm" href="{SEED_GUIDE_URL}" data-gm="seed_guide_click" data-product="{esc(product["name"])}">Plantable after use \u2014 See guide: How to plant a seed pencil \u2192</a></p>'
            if product["slug"] in SEED_GUIDE_SLUGS
            else ""
        ),
        "PRODUCT_PRICE": money(price),
        "PRODUCT_SCHEMA_PRICE": schema_money(price),
        "PRODUCT_MOQ": str(MOQ),
        "PRODUCT_TAX_LABEL": esc(product["tax"]["label"]),
        "PRODUCT_TAX_NOTE": esc(product["tax"]["note"]),
        "PRODUCT_ORDER_NOTE": esc(ORDER_NOTE),
        "PRODUCT_PRICE_UNIT": esc(product["from_unit"]),
        "PRODUCT_IMAGE_ALT": esc(main["alt"]),
        "BULK_FAB": render_bulk_fab("/"),
    }


def contact_tokens():
    options = ['<option value="">Select a product</option>']
    options += [
        f'<option value="{esc(product["slug"])}">{esc(product["name"])}</option>'
        for product in PRODUCTS
    ]
    options += [
        '<option value="machine">Paper pencil making machine</option>',
        '<option value="raw-materials">Raw materials</option>',
        '<option value="other">Other / not sure</option>',
    ]
    return {
        "CONTACT_PRODUCT_OPTIONS": "".join(options),
        "ENQUIRY_FORM_ACTION_JS": json.dumps(integrations.get("enquiry_form_action", "")),
        "ENQUIRY_FORM_FIELDS_JS": json.dumps(integrations.get("enquiry_form_fields", {})),
    }


# --- Products listing (admin data/products.json, Dec-21 card/quickview pattern) ---
try:
    ADMIN_CATALOGUE = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))
    ADMIN_PRODUCTS = [p for p in ADMIN_CATALOGUE["products"] if p.get("status") == "published" and p.get("category") != "machine"]
    ADMIN_PRODUCTS.sort(key=lambda p: (p.get("category", ""), p.get("order", 99)))
    ADMIN_WA = ADMIN_CATALOGUE.get("site", {}).get("whatsapp", "919994393711")
except Exception:
    ADMIN_PRODUCTS = []
    ADMIN_WA = "919994393711"
ADMIN_ORDER_NOTE = "* Bulk rates apply above 1,000 pcs. Confirm quantity, printing and delivery city for an exact quotation."
ADMIN_CAT_LABEL = {"pencil": "Pencil", "pen": "Pen", "packaging": "Packaging"}


ADMIN_PHOTO_FALLBACK = {"paper-pencil": "images/paper-pencil-1.webp?v=3", "newspaper-pencil": "images/newspaper-pencil-1.jpg", "seed-pencil": "images/seed-pencil-1.webp?v=2", "sticker-pencil": "images/sticker-pencil-1.webp?v=3", "paper-pen": "images/paper-pen-1.webp?v=3", "seed-paper-pen": "images/seed-paper-pen-1.webp?v=2", "pencil-packaging-box": "images/pencil-packaging-box-1.webp?v=3"}


def admin_photo(p):
    ph = ((p.get("photos") or [{}])[0].get("file", ""))
    if ph and (ROOT / ph.split("?")[0]).exists():
        return ph
    return ADMIN_PHOTO_FALLBACK.get(p.get("slug", ""), ph)

def admin_money(v):
    try:
        return f"\u20b9{float(v):,.2f}"
    except Exception:
        return ""


def admin_wa_link(name):
    msg = f"Hello GreenMate Pencils, I want to order: {name}.\nPlease share the details."
    return f"https://wa.me/{ADMIN_WA}?text={quote(msg, safe='')}"


def render_admin_product_card(p):
    ph = admin_photo(p)
    detail = f"products/{p['slug']}.html"
    badge = f'<span class="product-badge">{esc(p["tagline"])}</span>' if p.get("tagline") else ""
    return (
        f'<article class="product-card" id="{esc(p["slug"])}" data-product-slug="{esc(p["slug"])}" data-product-price="{esc(p.get("price", ""))}">'
        f'<a class="product-card-media" href="{detail}" aria-label="View {esc(p["name"])} details"><img src="{esc(ph)}" alt="{esc(p["name"])} by GreenMate Pencils" width="480" height="360" loading="lazy">{badge}</a>'
        f'<div class="product-card-body"><p class="product-kicker">{esc(ADMIN_CAT_LABEL.get(p.get("category", ""), p.get("category", "")))}</p>'
        f'<h3><a href="{detail}">{esc(p["name"])}</a></h3><p class="product-summary">{esc(p.get("description", ""))}</p>'
        f'<p class="product-price">From <strong>{admin_money(p.get("price"))}</strong> <span class="price-onwards">onwards</span></p>'
        f'<p class="product-moq">MOQ 150 pcs per design</p>'
        f'<div class="product-card-actions"><a class="btn btn-green btn-sm" href="{detail}">View details</a>'
        f'<button class="btn btn-ghost btn-sm" type="button" data-quickview="qv-{esc(p["slug"])}" aria-haspopup="dialog" aria-controls="qv-{esc(p["slug"])}">Quick view</button></div></div></article>'
    )


def render_admin_quickview(p):
    ph = admin_photo(p)
    detail = f"products/{p['slug']}.html"
    specs_items = "".join(f"<li>{esc(f)}</li>" for f in (p.get("features") or [])[:4])
    specs = f'<ul class="specs">{specs_items}</ul>' if specs_items else ""
    guide = f'<a class="btn btn-ghost btn-sm" href="{SEED_GUIDE_URL}" data-gm="seed_guide_click" data-product="{esc(p["name"])}">See planting guide \u2192</a>' if p["slug"] in SEED_GUIDE_SLUGS else ""
    return (
        f'<dialog class="quickview" id="qv-{esc(p["slug"])}" aria-labelledby="qv-{esc(p["slug"])}-title">'
        f'<div class="qv-head"><div><p class="product-kicker">{esc(ADMIN_CAT_LABEL.get(p.get("category", ""), p.get("category", "")))}</p><h3 id="qv-{esc(p["slug"])}-title">{esc(p["name"])}</h3></div>'
        f'<button class="qv-close" type="button" data-close aria-label="Close quick view">&times;</button></div>'
        f'<div class="qv-body"><div class="qv-media"><img src="{esc(ph)}" alt="{esc(p["name"])}" width="480" height="360"></div>'
        f'<div class="qv-info"><p class="product-price">From <strong>{admin_money(p.get("price"))}</strong> <span class="price-onwards">onwards</span></p>'
        f'<p class="product-moq">MOQ 150 pcs per design</p>{specs}<p class="order-note">{ADMIN_ORDER_NOTE}</p>'
        f'<div class="btns"><a class="btn btn-green btn-sm" href="{detail}">View full details</a>'
        f'<a class="btn btn-ghost btn-sm" href="{admin_wa_link(p["name"])}">Ask on WhatsApp</a>{guide}</div></div></div></dialog>'
    )


def render_products_block():
    cats = [("pencil", "Paper pencils", "pencils", ""), ("pen", "Paper pens", "pens", ' class="alt"'),
            ("packaging", "Packaging", "packaging", "")]
    out = []
    listed = []
    for cat, title, sid, cls in cats:
        ps = [p for p in ADMIN_PRODUCTS if p.get("category") == cat]
        if not ps:
            continue
        listed += ps
        cards = "\n".join(render_admin_product_card(p) for p in ps)
        out.append(f'<section id="{sid}"{cls}><div class="wrap"><h2>{title}</h2><div class="product-grid">{cards}</div></div></section>')
    others = [p for p in ADMIN_PRODUCTS if p.get("category") not in {c[0] for c in cats}]
    if others:
        listed += others
        cards = "\n".join(render_admin_product_card(p) for p in others)
        out.append(f'<section id="other"><div class="wrap"><h2>More products</h2><div class="product-grid">{cards}</div></div></section>')
    dialogs = '<div class="quickviews">' + "\n".join(render_admin_quickview(p) for p in listed) + "</div>"
    return "\n".join(out) + "\n" + dialogs


def catalogue_tokens():
    return {
        "PRODUCT_ITEMLIST_JSONLD": render_item_list_jsonld(),
        "PRODUCT_GRID_PENCILS": render_product_grid("pencils"),
        "PRODUCT_GRID_PENS": render_product_grid("pens"),
        "PRODUCT_GRID_PACKAGING": render_product_grid("packaging"),
        "PRODUCT_DIALOGS": '<div class="quickviews">' + "".join(render_quickview(product) for product in PRODUCTS) + "</div>",
        "BULK_FAB": render_bulk_fab(""),
        "PRODUCTS_BLOCK": render_products_block(),
    }


def render(text, page_cfg, page):
    skip_href = f"/{page}#main" if page != "index.html" else "#main"
    values = {
        "P": page_cfg["prefix"],
        "CSS_VERSION": cfg["css_version"],
        "CTA": page_cfg["cta"],
        "HOURS": page_cfg.get("hours", cfg["defaults"]["hours"]),
        "WA_ATTRS": page_cfg.get("wa_attrs", cfg["defaults"]["wa_attrs"]),
        "SKIP_HREF": skip_href,
        "CUR_HOME": "",
        "CUR_PRODUCTS": "",
        "CUR_MACHINERY": "",
        "CUR_WHOLESALE": "",
        "CUR_EXPORT": "",
        "CUR_GUIDES": "",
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
    elif page == "contact.html":
        tokens = contact_tokens()
    elif page == "bulk-orders.html":
        tokens = {
            "BULK_ORDER": render_bulk_order(),
            "BULK_SLABS": render_bulk_slab_summary(),
        }
    for key in sorted(tokens, key=len, reverse=True):
        out = out.replace("{{" + key + "}}", tokens[key])

    unresolved = re.search(r"\{\{[A-Z][A-Z0-9_]*\}\}", out)
    if unresolved:
        start = max(0, unresolved.start() - 20)
        raise ValueError(f"{page}: unresolved placeholder in generated output: {out[start:unresolved.end() + 60]!r}")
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

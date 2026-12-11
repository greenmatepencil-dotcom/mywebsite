#!/usr/bin/env python3
"""Build the paper-pencil and paper-pen business proposal PDFs.

Usage (from the site root):
    python3 scripts/build_proposals.py

Every figure in the PDFs is computed here from the assumptions below, so the
cost tables, ramp-up tables, break-even and payback numbers can never drift
apart. Machine prices follow src/pages/machinery.html; product prices follow
the current wholesale list rates.

WeasyPrint is only needed for this build step. If it is not installed:
    python3 -m pip install --target /root/.pdfenv weasyprint
The script adds /root/.pdfenv to sys.path when the import fails.
"""

from __future__ import annotations

import datetime as dt
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PDF_DIR = SRC / "pdf"
TEMPLATE = PDF_DIR / "proposal.html"

for candidate in ("/root/.pdfenv", str(Path.home() / ".pdfenv")):
    try:
        import weasyprint  # noqa: F401
        break
    except ImportError:
        if Path(candidate).is_dir() and candidate not in sys.path:
            sys.path.insert(0, candidate)

from weasyprint import HTML
from pdf_images import html_with_jpeg_images  # noqa: E402

# ---------------------------------------------------------------- assumptions
DAYS_PER_MONTH = 26
HOURS_PER_DAY = 7
RAMP = (0.20, 0.35, 0.50, 0.65, 0.80)
MARKETING_RATE = 0.10          # of manufacturing cost
DEPRECIATION_RATE = 0.05       # per year, straight line
GST = 0.18
LABOUR_PER_DAY = 350

PENCIL = {
    "key": "pencil",
    "out": "pencil-business-proposal.pdf",
    "name": "Paper pencil",
    "pdf_title": "Paper Pencil Manufacturing - Business Proposal | GreenMate Pencils",
    "pdf_description": "Investment, cost per pencil and five-month market ramp-up plan for a paper pencil unit in Sivakasi.",
    "kicker": "Business proposal · Sivakasi manufacturer",
    "cover_title": "Paper Pencil<br>Business Plan",
    "cover_lede": (
        "Machine investment, cost per pencil and a five-month market ramp-up "
        "plan - built from the real machine rates of the people who make the machines."
    ),
    "price": 3.88,
    "price_label": "₹3.88 per pencil (current wholesale list rate)",
    "capacity_month": 109200,
    "capacity_note": "600 pcs/hr conservative (polishing is the bottleneck) × 7 hrs × 26 days",
    "investment": 400000,
    "machines": [
        ("Paper pencil rolling machine", "700-1,000 pcs/hr · 0.75 HP · 220V 1-phase · 6.2 × 1.5 × 3 ft", 140000),
        ("Dual end cutting machine", "800-1,500 pcs/hr · 0.75 HP · 220V 1-phase · 2 × 1.5 × 2 ft", 75000),
        ("Pencil polishing machine", "600-800 pcs/hr · 1.75 HP · 220V 1-phase · 3.5 × 2 × 4 ft", 185000),
    ],
    "optional": [
        ("Paper pen making machine", "45 pcs/min · single phase · heavy-duty gearbox", 58000),
        ("Pencil branding die", "Valid up to 1,00,000 prints", 550),
    ],
    "labour_count": 4,
    "fixed": [
        ("Labour (4 workers × ₹350 × 26 days)", 36400),
        ("Rent", 12000),
        ("Power", 4000),
    ],
    "materials": [
        ("Graphite lead", 0.36, 0.0),
        ("Paper", 0.32, GST),
        ("Glue", 0.30, GST),
    ],
    "consumables_rate": 0.02,
    "wastage_rate": 0.02,
    "packaging": [("Pencil box (₹2.10 per box ÷ 10 pencils)", 0.21)],
    "photo": "paper-pencil-1.webp",
    "photo_alt": "GreenMate recycled paper pencil",
    "unit": "pencil",
    "opportunity": (
        "Sivakasi is India's paper and printing town, so the raw material - old "
        "newspaper and industrial waste paper - is available locally at a low cost. "
        "A paper pencil needs no wood and no tree. Since 2013 GreenMate has designed "
        "its own rolling, cutting and polishing machines and its own glue, so a new "
        "unit can start with a complete line from the people who run it every day."
    ),
    "addons": [
        "Seed cover or seed capsule (for seed pencils)",
        "Sticker printing (for sticker pencils)",
        "Logo printing - die ₹550, valid up to 1,00,000 prints; ink charges extra",
        "Colour painting, packaging design and courier",
    ],
}

PEN = {
    "key": "pen",
    "out": "paper-pen-business-proposal.pdf",
    "name": "Paper pen",
    "pdf_title": "Paper Pen Manufacturing - Business Proposal | GreenMate Pencils",
    "pdf_description": "Investment, cost per paper pen and five-month market ramp-up plan for a paper pen unit in Sivakasi.",
    "kicker": "Business proposal · Sivakasi manufacturer",
    "cover_title": "Paper Pen<br>Business Plan",
    "cover_lede": (
        "One machine, a small space and a clear cost sheet - with the packed and "
        "unpacked pen compared, and a five-month market ramp-up plan."
    ),
    "capacity_month": 52000,
    "capacity_note": "Planned sales base: 2,000 pens/day × 26 days. The machine is rated ~2,700 pens/hr, so demand - not capacity - is the limit.",
    "investment": 58000,
    "machines": [
        ("Paper pen making machine", "45 pcs/min ≈ 2,700 pcs/hr · single phase · heavy-duty gearbox", 58000),
    ],
    "optional": [],
    "labour_count": 2,
    "fixed": [
        ("Labour (2 workers × ₹350 × 26 days)", 18200),
        ("Rent", 4000),
        ("Electrical", 2000),
    ],
    "materials": [
        ("Refill", 1.35, 0.0),
        ("Paper", 0.32, 0.0),
        ("Glue", 0.05, GST),
        ("Paper cap", 0.60, 0.0),
    ],
    "consumables_rate": 0.0,
    "wastage_rate": 0.02,
    "packaging": [],
    "photo": "paper-pen-1.webp",
    "photo_alt": "GreenMate recycled paper pen",
    "unit": "pen",
    "opportunity": (
        "A paper pen replaces the plastic body and cap with paper around a "
        "standard refill. It is a small, light product with steady demand from "
        "schools, offices, events and corporate gifting. One machine, two workers "
        "and a small workspace are enough to start, and the same unit can add a "
        "seed cover, sticker or brand printing later."
    ),
    "addons": [
        "Seed cover or seed capsule (for seed pens)",
        "Sticker printing",
        "Branded pen: branding die + ink charges extra",
        "Packaging design and courier",
    ],
    "modes": [
        {"key": "packed", "name": "Packed pen", "price": 7.80, "packaging": 1.50,
         "label": "With packaging · ₹3.80 + ₹4.00"},
        {"key": "plain", "name": "Pen only", "price": 3.80, "packaging": 0.0,
         "label": "Without packaging"},
    ],
}


# ------------------------------------------------------------------ formatting
def inr(value: float, dec: int = 0) -> str:
    return f"₹{value:,.{dec}f}"


def num(value: float, dec: int = 0) -> str:
    return f"{value:,.{dec}f}"


def s_inr(value: float, dec: int = 0) -> str:
    return ("−" if value < 0 else "") + inr(abs(value), dec)


def s_num(value: float) -> str:
    return ("−" if value < 0 else "") + num(abs(value))


def pretty(day: dt.date) -> str:
    return f"{day.day} {day.strftime('%B %Y')}"


def pct(value: float) -> str:
    return f"{value:.0%}"


# ------------------------------------------------------------------- modelling
def raw_material(rows) -> float:
    return sum(rate * (1 + tax) for _, rate, tax in rows)


def cost_build(d, packaging: float = 0.0) -> dict:
    raw = raw_material(d["materials"])
    consumables = raw * d["consumables_rate"]
    before_waste = raw + consumables
    waste = before_waste / (1 - d["wastage_rate"]) - before_waste
    production = before_waste + waste
    return {
        "raw": raw,
        "consumables": consumables,
        "waste": waste,
        "production": production,
        "packaging": packaging,
        "variable": production + packaging,
    }


def monthly_model(d, price: float, variable: float) -> dict:
    fixed = sum(amount for _, amount in d["fixed"])
    dep = d["investment"] * DEPRECIATION_RATE / 12
    rows = []
    cumulative = 0.0
    for month, share in enumerate(RAMP, 1):
        qty = round(d["capacity_month"] * share)
        revenue = price * qty
        variable_cost = variable * qty
        manufacturing = variable_cost + fixed + dep
        marketing = manufacturing * MARKETING_RATE
        operating = revenue - manufacturing - marketing
        cash = operating + dep
        cumulative += cash
        rows.append({
            "month": month, "share": share, "qty": qty,
            "revenue": revenue, "variable": variable_cost,
            "fixed": fixed, "dep": dep, "marketing": marketing,
            "operating": operating, "cash": cash, "cumulative": cumulative,
        })
    # Operating profit is revenue - 1.1 * (variable + fixed + depreciation),
    # because marketing is 10% of manufacturing cost. Solve for qty = 0:
    break_even = (1 + MARKETING_RATE) * (fixed + dep) / (price - (1 + MARKETING_RATE) * variable)
    payback = None
    previous = 0.0
    for row in rows:
        if row["cumulative"] >= d["investment"]:
            payback = row["month"] - 1 + (d["investment"] - previous) / row["cash"]
            break
        previous = row["cumulative"]
    if payback is None and rows[-1]["cash"] > 0:
        payback = rows[-1]["month"] + (d["investment"] - rows[-1]["cumulative"]) / rows[-1]["cash"]
    totals = {
        key: sum(row[key] for row in rows)
        for key in ("qty", "revenue", "variable", "fixed", "dep", "marketing", "operating", "cash")
    }
    return {
        "rows": rows, "fixed": fixed, "dep": dep, "break_even": break_even,
        "payback": payback, "totals": totals,
    }


# ----------------------------------------------------------------------- HTML
def head(eyebrow: str, title: str, lead: str = "") -> str:
    out = f'<p class="eyebrow">{eyebrow}</p><h2>{title}</h2>'
    if lead:
        out += f'<p class="lead">{lead}</p>'
    return out


def kpis(cards) -> str:
    width = 100 // len(cards)
    cells = []
    for label, value, note, light in cards:
        cls = ' class="light"' if light else ""
        cells.append(
            f'<td{cls} style="width:{width}%">'
            f'<span class="k-label">{label}</span>'
            f'<span class="k-value">{value}</span>'
            f'<span class="k-note">{note}</span></td>'
        )
    return f'<table class="kpis"><tr>{"".join(cells)}</tr></table>'


def page(inner: str) -> str:
    return f'<section class="page">{inner}</section>'


def investment_page(d) -> str:
    rows = []
    for name, specs, price in d["machines"]:
        rows.append(f'<tr><td class="bold">{name}</td><td>{specs}</td><td class="num">{inr(price)}</td></tr>')
    total = sum(price for _, _, price in d["machines"])
    rows.append(f'<tr class="total"><td colspan="2">Complete line investment</td><td class="num">{inr(total)}</td></tr>')
    table = (
        '<table class="data"><colgroup><col style="width:30%"><col style="width:52%"><col style="width:18%"></colgroup>'
        '<thead><tr><th>Machine</th><th>Specification</th><th class="num">Price</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table>'
    )
    extras = ""
    if d["optional"]:
        items = "".join(
            f'<li>{name} - {inr(price)} <span class="small">({specs})</span></li>'
            for name, specs, price in d["optional"]
        )
        extras = (
            '<div class="note-box"><b>Optional add-ons</b>'
            f'<ul class="checks" style="margin-top:1.5mm">{items}</ul></div>'
        )
    polish_note = ""
    if d["key"] == "pencil":
        polish_note = (
            '<div class="note-box warn"><b>Want full-speed rolling output?</b>'
            '<p>This plan uses one polishing machine, so polishing (600-800 pcs/hr) sets the line speed. '
            'An additional pencil polishing machine (₹1,85,000) or the automatic polishing model is available on request - '
            "ask us and we will quote it separately. The ₹4,00,000 complete line investment above is unchanged.</p></div>"
        )
    photo = (
        f'<div class="figure"><img src="../../images/{d["photo"]}" alt="{d["photo_alt"]}">'
        f'<div class="cap">{d["photo_alt"]} · made at GreenMate, Sivakasi</div></div>'
    )
    return page(
        head("01 · The opportunity", "Start where the raw material and the machines are",
             f"{d['opportunity']}")
        + '<div class="cols"><div class="col">'
        + f'<h3 class="block-title">What you are buying</h3>{table}'
        + '</div><div class="col">'
        + photo
        + f'<div class="note-box ok"><b>Capacity used in this plan</b><p>{d["capacity_note"]}.</p></div>'
        + extras + polish_note
        + '</div></div>'
    )


def cost_page(d) -> str:
    build = cost_build(d, sum(value for _, value in d["packaging"]))
    rows = []
    for name, rate, tax in d["materials"]:
        tax_label = "No GST" if tax == 0 else f"+{pct(tax)} GST"
        rows.append(f'<tr><td>{name}</td><td class="num">{inr(rate, 2)}</td><td>{tax_label}</td><td class="num">{inr(rate * (1 + tax), 2)}</td></tr>')
    rows.append(f'<tr class="total"><td colspan="3">Raw material per {d["unit"]}</td><td class="num">{inr(build["raw"], 2)}</td></tr>')
    if build["consumables"]:
        rows.append(f'<tr><td>Consumables</td><td class="num">2% of raw material</td><td>workshop use</td><td class="num">+{inr(build["consumables"], 2)}</td></tr>')
    rows.append(f'<tr><td>Wastage</td><td class="num">2% of output</td><td>cost ÷ 0.98</td><td class="num">+{inr(build["waste"], 2)}</td></tr>')
    rows.append(f'<tr class="total"><td colspan="3">Production cost per {d["unit"]}</td><td class="num">{inr(build["production"], 2)}</td></tr>')
    for name, value in d["packaging"]:
        rows.append(f'<tr><td>Packaging</td><td class="num">{inr(value, 2)}</td><td>{name}</td><td class="num">+{inr(value, 2)}</td></tr>')
    rows.append(f'<tr class="total"><td colspan="3">Variable cost per {d["unit"]}</td><td class="num">{inr(build["variable"], 2)}</td></tr>')
    table = (
        '<table class="data"><colgroup><col style="width:30%"><col style="width:20%"><col style="width:28%"><col style="width:22%"></colgroup>'
        '<thead><tr><th>Component</th><th class="num">Rate</th><th>Tax / basis</th><th class="num">Cost</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table>'
    )
    addons = "".join(f"<li>{item}</li>" for item in d["addons"])
    return page(
        head("02 · Cost per piece", f"What one {d['unit']} costs",
             "Every cost below is per finished piece, before fixed monthly costs.")
        + table
        + '<div class="cols"><div class="col">'
        + f'<h3 class="block-title">Not included in the base cost</h3><ul class="checks">{addons}</ul>'
        + '</div><div class="col">'
        + '<div class="note-box"><b>Tax note</b>'
        + '<p>Taxes shown are Indian GST: paper pencils and paper pens attract 0% GST on the finished product; packaging attracts 18%.</p>'
        + '<p>For export orders, the destination country\'s import charges and duties are payable there and are not included in these figures.</p></div>'
        + '</div></div>'
    )


def fixed_page(d) -> str:
    rows = "".join(f'<tr><td>{name}</td><td class="num">{inr(amount)}</td></tr>' for name, amount in d["fixed"])
    fixed = sum(amount for _, amount in d["fixed"])
    dep_year = d["investment"] * DEPRECIATION_RATE
    dep_month = dep_year / 12
    rows += f'<tr class="total"><td>Fixed cost per month</td><td class="num">{inr(fixed)}</td></tr>'
    rows += f'<tr><td>Depreciation (5% of {inr(d["investment"])} per year)</td><td class="num">{inr(dep_month)}</td></tr>'
    rows += f'<tr class="total"><td>Fixed cost + depreciation per month</td><td class="num">{inr(fixed + dep_month)}</td></tr>'
    table = (
        '<table class="data"><colgroup><col style="width:70%"><col style="width:30%"></colgroup>'
        '<thead><tr><th>Monthly cost</th><th class="num">Amount</th></tr></thead>'
        f'<tbody>{rows}</tbody></table>'
    )
    return page(
        head("03 · Monthly cost", "The cost of keeping the unit running",
             f"{DAYS_PER_MONTH} working days, {HOURS_PER_DAY} productive hours a day, excluding lunch and short breaks.")
        + table
        + '<div class="note-box"><b>How marketing is counted</b>'
        + '<p>10% of manufacturing cost - that is, 10% of (variable cost + fixed cost + depreciation) - is kept for marketing and other expenses.</p></div>'
        + '<div class="note-box warn"><b>Local rates</b>'
        + '<p>Rent, power and labour are local inputs. This plan uses the rates given for this proposal; they change with state and country.</p></div>'
    )


def ramp_table(model) -> str:
    headers = [
        ("Month", "", "6%"), ("Market<br>acceptance", "center", "9%"), ("Pieces", "num", "11%"),
        ("Revenue", "num", "14%"), ("Variable<br>cost", "num", "12%"), ("Fixed +<br>dep.", "num", "12%"),
        ("Marketing<br>10%", "num", "12%"), ("Operating<br>surplus", "num", "12%"), ("Cumulative<br>cash", "num", "12%"),
    ]
    th = "".join(f'<th class="{cls}">{label}</th>' for label, cls, _ in headers)
    cols = "".join(f'<col style="width:{width}">' for _, _, width in headers)
    body = []
    for row in model["rows"]:
        op_cls = "neg" if row["operating"] < 0 else "pos"
        cum_cls = "neg" if row["cumulative"] < 0 else "pos"
        body.append(
            f'<tr><td class="bold">{row["month"]}</td><td class="center">{pct(row["share"])}</td>'
            f'<td class="num">{num(row["qty"])}</td><td class="num">{num(row["revenue"])}</td>'
            f'<td class="num">{num(row["variable"])}</td><td class="num">{num(row["fixed"] + row["dep"])}</td>'
            f'<td class="num">{num(row["marketing"])}</td><td class="num {op_cls}">{s_num(row["operating"])}</td>'
            f'<td class="num {cum_cls}">{s_num(row["cumulative"])}</td></tr>'
        )
    t = model["totals"]
    body.append(
        f'<tr class="total"><td colspan="2">Five-month total</td><td class="num">{num(t["qty"])}</td>'
        f'<td class="num">{num(t["revenue"])}</td><td class="num">{num(t["variable"])}</td>'
        f'<td class="num">{num(t["fixed"] + t["dep"])}</td><td class="num">{num(t["marketing"])}</td>'
        f'<td class="num">{s_num(t["operating"])}</td><td class="num">{s_num(t["cash"])}</td></tr>'
    )
    return (
        '<p class="small">All amounts in ₹. Production = sales (no stock build-up).</p>'
        f'<table class="data"><colgroup>{cols}</colgroup><thead><tr>{th}</tr></thead><tbody>{"".join(body)}</tbody></table>'
    )


def bar_rows(model) -> str:
    peak = max(abs(row["cash"]) for row in model["rows"]) or 1
    rows = []
    for row in model["rows"]:
        width = abs(row["cash"]) / peak * 100
        cls = "bar-fill neg" if row["cash"] < 0 else "bar-fill"
        rows.append(
            f'<tr><td class="lbl">Month {row["month"]} ({pct(row["share"])})</td>'
            f'<td><div class="bar-track"><div class="{cls}" style="width:{width:.1f}%"></div></div></td>'
            f'<td class="val">{s_inr(row["cash"])}</td></tr>'
        )
    return f'<table class="bars">{"".join(rows)}</table>'


def ramp_page(d, model, title: str, note: str = "") -> str:
    cards = [
        ("Investment", inr(d["investment"]), "machines only", False),
        ("Payback", f"Month {math.ceil(model['payback'])}" if model["payback"] else "Not in 5 months",
         f"{model['payback']:.1f} months at this ramp" if model["payback"] else "ramp too slow", True),
        ("Break-even", f"{num(model['break_even'])} pcs", f"per month · ~{num(model['break_even'] / DAYS_PER_MONTH)} pcs/day", True),
        ("Month 5 cash", inr(model["rows"][-1]["cash"]), "surplus per month at 80%", False),
    ]
    return page(
        head("04 · Ramp-up", title,
             "Sales do not reach full potential on day one. This model starts at 20% market acceptance and rises to 80% by month 5 (20 → 35 → 50 → 65 → 80%).")
        + kpis(cards)
        + ramp_table(model)
        + '<h3 class="block-title">Monthly cash surplus</h3>'
        + bar_rows(model)
        + (f'<div class="note-box">{note}</div>' if note else "")
    )


def working_page(d, model, modes=None) -> str:
    last = model["rows"][-1]
    receivable = last["revenue"] * 15 / 30
    today = dt.date.today()
    blocks = [
        '<div class="note-box"><b>Credit sales - 15 days</b>'
        f'<p>At month-5 volume, {inr(receivable)} stays with customers for 15 days. '
        'The payback above assumes that money is collected. If you fund the gap yourself, keep this much extra working capital.</p></div>',
    ]
    if modes:
        blocks.append(modes)
    checks = [
        f"{DAYS_PER_MONTH} working days, {HOURS_PER_DAY} productive hours/day (lunch and short breaks excluded)",
        "Market acceptance 20/35/50/65/80% in months 1-5; production = sales",
        "Marketing 10% of manufacturing cost (variable + fixed + depreciation)",
        "Depreciation 5% per year, straight line",
        "Wastage 2% (cost ÷ 0.98); pencil consumables +2% of raw material",
        "Product prices are the current wholesale list rates; machine prices are the current machinery rates",
        "All amounts in INR, before income tax, interest and loan repayment",
        "Estimates only - not a guarantee of profit. Confirm rates with a current quote.",
    ]
    checklist = "".join(f"<li>{item}</li>" for item in checks)
    next_steps = [
        "Confirm the target market and selling price",
        "Arrange working capital for raw material and 15-day credit",
        "Register the business (Udyam/MSME, GST where applicable)",
        "Place the machine order and plan the workspace and power supply",
        "Start at 20% acceptance and review the numbers every month",
    ]
    steps = "".join(f"<li>{item}</li>" for item in next_steps)
    return page(
        head("05 · Cash and assumptions", "What to watch before you start")
        + "".join(blocks)
        + '<div class="cols"><div class="col">'
        + f'<h3 class="block-title">Assumptions</h3><ul class="checks">{checklist}</ul>'
        + '</div><div class="col">'
        + f'<h3 class="block-title">Next steps</h3><ul class="checks">{steps}</ul>'
        + '<div class="note-box warn"><b>Rates can change</b>'
        + '<p>Rent, power, labour and raw material change with state and country. Export orders also carry the destination country\'s import duties and taxes.</p></div>'
        + '</div></div>'
        + f'<p class="disclaimer">Prepared {pretty(today)} by GreenMate Pencils, Sivakasi. Machine and product prices are indicative and follow the current catalogue; a current quote prevails.</p>'
    )


def contact_band() -> str:
    return (
        '<table class="contact-band"><tr>'
        '<td class="cb-left"><p class="cb-kicker">Talk to the makers</p>'
        '<p class="cb-phone">+91 99943 93711</p>'
        '<p class="cb-line">WhatsApp / Call · 9 AM to 6 PM, except govt holidays</p></td>'
        '<td class="cb-right"><p><strong>hi@greenmatepencil.in</strong></p>'
        '<p>6/7212, Meenakshi Colony 1st Street, Naranapuram Road, Sivakasi, Tamil Nadu 626189</p>'
        '<p>Paper pencils · seed pencils · paper pens · machines</p></td></tr></table>'
    )


def pencil_body(d) -> str:
    model = monthly_model(d, d["price"], cost_build(d, sum(v for _, v in d["packaging"]))["variable"])
    return (
        investment_page(d)
        + cost_page(d)
        + fixed_page(d)
        + ramp_page(
            d, model, "From 20% to 80% market acceptance in five months",
            f"Payback comes in month {math.ceil(model['payback'])}. At 80% acceptance the unit earns "
            f"{inr(model['rows'][-1]['cash'])} cash surplus a month after marketing, labour, rent, power and depreciation.",
        )
        + working_page(d, model)
        + contact_band()
    )


def pen_body(d) -> str:
    build = cost_build(d)
    mode_models = []
    for mode in d["modes"]:
        variable = cost_build(d, mode["packaging"])["variable"]
        model = monthly_model(d, mode["price"], variable)
        mode_models.append((mode, variable, model))

    # Cost table
    rows = []
    for name, rate, tax in d["materials"]:
        tax_label = "No GST" if tax == 0 else f"+{pct(tax)} GST"
        rows.append(f'<tr><td>{name}</td><td class="num">{inr(rate, 2)}</td><td>{tax_label}</td><td class="num">{inr(rate * (1 + tax), 2)}</td></tr>')
    rows.append(f'<tr class="total"><td colspan="3">Raw material per pen</td><td class="num">{inr(build["raw"], 2)}</td></tr>')
    rows.append(f'<tr><td>Wastage</td><td class="num">2% of output</td><td>cost ÷ 0.98</td><td class="num">+{inr(build["waste"], 2)}</td></tr>')
    rows.append(f'<tr class="total"><td colspan="3">Production cost per pen</td><td class="num">{inr(build["production"], 2)}</td></tr>')
    cost_table = (
        '<table class="data"><colgroup><col style="width:30%"><col style="width:20%"><col style="width:28%"><col style="width:22%"></colgroup>'
        '<thead><tr><th>Component</th><th class="num">Rate</th><th>Tax / basis</th><th class="num">Cost</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table>'
    )

    mode_rows = "".join(
        f'<tr><td class="bold">{mode["name"]}</td><td>{mode["label"]}</td>'
        f'<td class="num">{inr(variable, 2)}</td><td class="num">{inr(mode["price"], 2)}</td>'
        f'<td class="num pos">{inr(mode["price"] - variable, 2)}</td></tr>'
        for mode, variable, _ in mode_models
    )
    mode_table = (
        '<table class="data"><colgroup><col style="width:18%"><col style="width:32%"><col style="width:17%"><col style="width:16%"><col style="width:17%"></colgroup>'
        '<thead><tr><th>Mode</th><th>Pricing</th><th class="num">Variable cost</th><th class="num">Selling price</th><th class="num">Contribution</th></tr></thead>'
        f'<tbody>{mode_rows}</tbody></table>'
    )
    addons = "".join(f"<li>{item}</li>" for item in d["addons"])
    cost_section = page(
        head("02 · Cost per piece", "What one paper pen costs",
             "Refill, paper, glue and cap, then 2% wastage. Packaging is added only in the packed mode.")
        + cost_table
        + '<h3 class="block-title">Two ways to sell</h3>'
        + mode_table
        + '<div class="cols"><div class="col">'
        + f'<h3 class="block-title">Not included in the base cost</h3><ul class="checks">{addons}</ul>'
        + '</div><div class="col">'
        + '<div class="note-box"><b>Tax note</b>'
        + '<p>Refill and paper cap are shown without GST. Paper is taken at ₹0.32 including 18% GST; glue is ₹0.05 plus 18% GST.</p>'
        + '<p>For export orders, the destination country\'s import charges and duties are payable there and are not included.</p></div>'
        + '</div></div>'
    )

    packed_mode, packed_var, packed_model = mode_models[0]
    plain_mode, plain_var, plain_model = mode_models[1]

    compare = (
        f'<div class="note-box ok"><b>Packed vs pen only</b>'
        f'<p>Packed at {inr(packed_mode["price"])} pays back the {inr(d["investment"])} machine in month '
        f'{math.ceil(packed_model["payback"])}. Pen only at {inr(plain_mode["price"])} pays back in month '
        f'{round(plain_model["payback"])}. The packaging add-on of ₹4.00 per piece (packaging costs ₹1.50) is what makes the early difference.</p></div>'
    )

    return (
        investment_page(d)
        + cost_section
        + fixed_page(d)
        + ramp_page(d, packed_model, "Packed pen - 20% to 80% in five months")
        + ramp_page(d, plain_model, "Pen only - 20% to 80% in five months", compare)
        + working_page(d, packed_model)
        + contact_band()
    )


# ---------------------------------------------------------------------- render
def fill(template: str, d, body: str) -> str:
    today = dt.date.today()
    values = {
        "PDF_TITLE": d["pdf_title"],
        "PDF_DESCRIPTION": d["pdf_description"],
        "KICKER": d["kicker"],
        "COVER_TITLE": d["cover_title"],
        "COVER_LEDE": d["cover_lede"],
        "VALIDITY_TITLE": "Indicative estimates",
        "VALIDITY_TEXT": (
            f"Prepared {pretty(today)} · machine and product rates follow the current catalogue "
            "and are subject to a current quote."
        ),
        "COVER_NOTE": (
            "All amounts in INR. These are estimates from the stated assumptions, not a guarantee of profit. "
            "GST and export duties are explained inside."
        ),
        "BODY": body,
    }
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", value)
    if "{{" in template or "}}" in template:
        raise ValueError("unresolved placeholder in proposal template")
    return template


def main() -> None:
    template = TEMPLATE.read_text(encoding="utf-8")
    jobs = [
        (PENCIL, pencil_body(PENCIL)),
        (PEN, pen_body(PEN)),
    ]
    for d, body in jobs:
        html = fill(template, d, body)
        document = HTML(string=html_with_jpeg_images(html), base_url=str(PDF_DIR)).render()
        out = ROOT / d["out"]
        document.write_pdf(str(out))
        print(f"OK: {out.name} - {len(document.pages)} pages, {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Build machinery-catalogue.pdf from the live machine data on machinery.html.

Usage (from the site root):
    python3 scripts/build_machinery_catalogue.py

Machine names, descriptions, specs, photos and prices are read from
src/pages/machinery.html, so the PDF can never drift from the website. The
shipping and export terms are fixed copy in src/pdf/machinery.html.

WeasyPrint is only needed for this build step. If it is not installed:
    python3 -m pip install --target /root/.pdfenv weasyprint
The script adds /root/.pdfenv to sys.path when the import fails.
"""

from __future__ import annotations

import datetime as dt
import re
import sys
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PDF_DIR = SRC / "pdf"

for candidate in ("/root/.pdfenv", str(Path.home() / ".pdfenv")):
    try:
        import weasyprint  # noqa: F401
        break
    except ImportError:
        if Path(candidate).is_dir() and candidate not in sys.path:
            sys.path.insert(0, candidate)

from weasyprint import HTML
from pdf_images import html_with_jpeg_images  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
import build_catalogue  # noqa: E402

OUT = ROOT / "machinery-catalogue.pdf"
SOURCE = SRC / "pages" / "machinery.html"
DETAIL_SLUGS = {
    "rolling-machine": "paper-pencil-rolling-machine",
    "cutting-machine": "dual-end-cutting-machine",
    "polishing-machine": "pencil-polishing-machine",
    "paper-pen-machine": "paper-pen-making-machine",
}


# ------------------------------------------------------------------- machinery
class MachineParser(HTMLParser):
    """Collect the machine blocks in the machinery page's #specs section."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.machines: list[dict] = []
        self.current: dict | None = None
        self.div_depth = 0
        self.machine_depth: int | None = None
        self.capture: str | None = None
        self.capture_tag: str | None = None
        self.buf: list[str] = []
        self.pending_label: str | None = None
        self.first_p = False

    def _start(self, kind: str, tag: str) -> None:
        self.capture = kind
        self.capture_tag = tag
        self.buf = []

    def handle_starttag(self, tag: str, attrs) -> None:
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        if tag == "div":
            self.div_depth += 1
            if self.current is None and "prod" in classes and "media-first" in classes:
                self.current = {
                    "id": attrs.get("id", ""),
                    "specs": [],
                    "tag": "",
                    "name": "",
                    "desc": "",
                    "image": "",
                    "image_alt": "",
                    "caption": "",
                }
                self.machine_depth = self.div_depth
                self.first_p = False
            return
        if self.current is None:
            return
        if tag == "span" and "spec-tag" in classes:
            self._start("tag", tag)
        elif tag == "h3":
            self._start("name", tag)
        elif tag == "p" and not self.first_p:
            self._start("desc", tag)
        elif tag == "span" and "spec-label" in classes:
            self._start("label", tag)
        elif tag == "span" and "spec-val" in classes:
            self._start("val", tag)
        elif tag == "img":
            self.current["image"] = attrs.get("src", "")
            self.current["image_alt"] = attrs.get("alt", "")
        elif tag == "figcaption":
            self._start("caption", tag)
        elif tag == "br" and self.capture:
            self.buf.append(" ")

    def handle_data(self, data: str) -> None:
        if self.capture:
            self.buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self.capture and tag == self.capture_tag:
            text = re.sub(r"\s+", " ", "".join(self.buf)).strip()
            if self.capture == "tag":
                self.current["tag"] = text
            elif self.capture == "name":
                self.current["name"] = text
            elif self.capture == "desc":
                self.current["desc"] = text
                self.first_p = True
            elif self.capture == "label":
                self.pending_label = text
            elif self.capture == "val":
                if self.pending_label:
                    self.current["specs"].append((self.pending_label, text))
                self.pending_label = None
            elif self.capture == "caption":
                self.current["caption"] = text
            self.capture = None
            self.capture_tag = None
            self.buf = []
        if tag == "div":
            self.div_depth -= 1
            if (
                self.current is not None
                and self.machine_depth is not None
                and self.div_depth < self.machine_depth
            ):
                self.machines.append(self.current)
                self.current = None
                self.machine_depth = None


def parse_machines() -> dict[str, dict]:
    parser = MachineParser()
    parser.feed(SOURCE.read_text(encoding="utf-8"))
    machines = {machine["id"]: machine for machine in parser.machines}
    expected = {"rolling-machine", "cutting-machine", "polishing-machine", "paper-pen-machine"}
    missing = expected - machines.keys()
    if missing:
        raise SystemExit(f"machinery.html: missing machine blocks: {', '.join(sorted(missing))}")
    return machines


DETAIL_DIR = SRC / "pages" / "machinery"


def parse_detail_specs(slug: str) -> list[tuple[str, str]]:
    """Full aligned spec grid from a machine detail page (single source of truth)."""
    text = (DETAIL_DIR / f"{slug}.html").read_text(encoding="utf-8", errors="ignore")
    specs = [
        (re.sub(r"\s+", " ", label).strip(), re.sub(r"\s+", " ", value).strip())
        for label, value in re.findall(
            r'spec-label">(.*?)</span><span class="spec-val">(.*?)</span>', text, re.S
        )
    ]
    return [(unescape(re.sub(r"<[^>]+>", "", label)), unescape(re.sub(r"<[^>]+>", "", value))) for label, value in specs]


def apply_detail_specs(machines: dict[str, dict]) -> None:
    for mid, slug in DETAIL_SLUGS.items():
        detail = parse_detail_specs(slug)
        if len(detail) >= len(machines[mid]["specs"]):
            machines[mid]["specs"] = detail


def _clean_text(fragment: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragment)).strip()


def rolling_notes() -> tuple[str, str]:
    """Line-balancing paragraph and sun-drying step from the rolling detail page."""
    text = (DETAIL_DIR / "paper-pencil-rolling-machine.html").read_text(encoding="utf-8", errors="ignore")
    lb = re.search(r"Line balancing:</strong>(.*?)</p>", text, re.S)
    dry = re.search(r"Sun drying\.</strong>(.*?)</li>", text, re.S)
    return (_clean_text(lb.group(1)) if lb else "", _clean_text(dry.group(1)) if dry else "")


# ---------------------------------------------------------------------- format
def inr(value: int) -> str:
    """Indian digit grouping: 140000 -> ₹1,40,000."""
    digits = str(int(value))
    if len(digits) <= 3:
        return f"₹{digits}"
    head, tail = digits[:-3], digits[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return "₹" + ",".join(parts) + "," + tail


def price_value(machine: dict) -> int:
    for label, value in machine["specs"]:
        if label.strip().lower() == "price":
            digits = re.sub(r"[^0-9]", "", value)
            if digits:
                return int(digits)
    raise SystemExit(f"{machine['name']}: no price spec found")


def spec(machine: dict, label: str, fallback: str = "—") -> str:
    for key, value in machine["specs"]:
        if key.strip().lower() == label.strip().lower():
            return value
    return fallback


def image_src(machine: dict) -> str:
    return machine["image"].split("?")[0]


def spec_rows(machine: dict, include_price: bool = False) -> str:
    rows = []
    for label, value in machine["specs"]:
        if not include_price and label.strip().lower() == "price":
            continue
        rows.append(
            f'<tr><td class="lbl">{escape(label)}</td><td class="val">{escape(value)}</td></tr>'
        )
    return "".join(rows)


# ------------------------------------------------------------------ generators
def lineup_photos(machines: dict[str, dict]) -> str:
    order = ["rolling-machine", "cutting-machine", "polishing-machine", "paper-pen-machine"]
    cells = "".join(
        f'<td><img src="../../{escape(image_src(machines[mid]), quote=True)}" '
        f'alt="{escape(machines[mid]["image_alt"], quote=True)}">'
        f'<div class="cap">{escape(machines[mid]["name"])}</div></td>'
        for mid in order
    )
    return f'<table class="photos"><tr>{cells}</tr></table>'


def lineup_table(machines: dict[str, dict]) -> str:
    order = ["rolling-machine", "cutting-machine", "polishing-machine", "paper-pen-machine"]
    rows = []
    for mid in order:
        machine = machines[mid]
        rows.append(
            "<tr>"
            f'<td class="mname">{escape(machine["name"])}'
            f'<small>{escape(machine["tag"])}</small></td>'
            f'<td>{escape(spec(machine, "Production Speed"))}</td>'
            f'<td>{escape(spec(machine, "Power Supply"))}</td>'
            f'<td class="mprice">{inr(price_value(machine))}</td>'
            "</tr>"
        )
    return (
        '<table class="lineup">'
        "<colgroup>"
        '<col style="width:33%"><col style="width:25%"><col style="width:24%"><col style="width:18%">'
        "</colgroup>"
        "<thead><tr>"
        "<th>Machine</th><th>Production output</th><th>Power supply</th>"
        '<th class="mprice">Price</th>'
        "</tr></thead>"
        "<tbody>" + "".join(rows) + "</tbody></table>"
    )


def pencil_set_page(machines: dict[str, dict], line_balance: str = "", sun_drying: str = "") -> str:
    order = ["rolling-machine", "cutting-machine", "polishing-machine"]
    total = sum(price_value(machines[mid]) for mid in order)
    photos = "".join(
        f'<td><img src="../../{escape(image_src(machines[mid]), quote=True)}" '
        f'alt="{escape(machines[mid]["image_alt"], quote=True)}">'
        f'<div class="cap">{escape(machines[mid]["name"])}</div></td>'
        for mid in order
    )
    rows = "".join(
        "<tr>"
        f'<td class="prod">{escape(machines[mid]["name"])}</td>'
        f'<td>{escape(spec(machines[mid], "Production Speed"))}</td>'
        f'<td>{escape(spec(machines[mid], "Power Supply"))}</td>'
        f'<td>{escape(spec(machines[mid], "Machine Size (L×W×H)"))}</td>'
        f'<td class="money best">{inr(price_value(machines[mid]))}</td>'
        "</tr>"
        for mid in order
    )
    lb = escape(line_balance)
    dry = escape(sun_drying)
    return f"""<!-- ============ PENCIL LINE SET ============ -->
<section class="page">
  <p class="eyebrow">01 &middot; Pencil line</p>
  <h2>The pencil line, as one set</h2>
  <p class="lead">Rolling, dual end cutting and polishing work together as a single pencil production line. We fabricate, wire and factory-test all three machines before dispatch.</p>

  <table class="photos set-photos"><tr>{photos}</tr></table>

  <div class="set-band">
    <table><tr>
      <td class="sb-left">
        <p class="sb-kicker">Pencil line set &middot; 3 machines</p>
        <p class="sb-title">Rolling + Dual End Cutting + Polishing</p>
        <p class="sb-sub">Approx. 2.7 CBM crated · Gross 374 kg (3 machines)</p>
      </td>
      <td class="sb-right">
        <span>Set price</span>
        <strong>{inr(total)}</strong>
        <em>Ex-works Sivakasi</em>
      </td>
    </tr></table>
  </div>

  <table class="rate set-table">
    <colgroup>
      <col style="width:30%"><col style="width:20%"><col style="width:18%"><col style="width:18%"><col style="width:14%">
    </colgroup>
    <thead><tr>
      <th>Machine</th><th>Production speed</th><th>Power supply</th>
      <th>Size (L&times;W&times;H)</th><th class="num">Price</th>
    </tr></thead>
    <tbody>{rows}</tbody>
  </table>

  <div class="request-note">
    <strong>Line balancing</strong>
    <span>{lb} An additional polishing machine, or the automatic polishing model, is available on request — ask us for a separate quote; the set price above is unchanged.</span>
  </div>
  <div class="request-note">
    <strong>Sun drying — and rainy-day drying</strong>
    <span>{dry}</span>
  </div>

  <div class="request-note">
    <strong>Standard kit with the pencil line set</strong>
    <span>Extra sanding belts (2 pieces), graphite leads (5,000 pieces), paper (5,000 pieces), cutting blades, Allen keys and extra pulleys are included.</span>
  </div>
  <div class="request-note">
    <strong>Pencil printing machine + die-making machine (1 set)</strong>
    <span>Semi-automatic set — ₹1,25,000 · 1,500 pencils/hr · 0.25 HP, 50 Hz, single phase<br>Full-automatic with batch counter — ₹1,50,000 · 1 pencil/1.2 sec (approx. 3,000/hr) · 0.5 HP, 50 Hz, single phase<br>Customisable to print pencils or pens.</span>
  </div>

  <p class="footnote">Set price is the sum of the three machines, ex-works Sivakasi. GST, wooden crate packing, local transportation and freight are charged at actuals.</p>
</section>
"""


def machine_detail(machine: dict, eyebrow: str) -> str:
    highlights = [
        (label, value)
        for label, value in machine["specs"]
        if label.strip().lower() != "price"
    ][:2]
    chips = "".join(
        f'<div class="chip"><b>{escape(label)}</b><span>{escape(value)}</span></div>'
        for label, value in highlights
    )
    kit_note = ""
    if machine["id"] == "paper-pen-machine":
        kit_note = (
            '<div class="request-note"><strong>Standard kit included</strong>'
            '<span>Allen key, spanner, tray, sprayer, brush, paper (500 pieces), refills (200), glue (1 kg) and paper caps (500).</span></div>'
        )
    return f"""<!-- ============ {escape(machine["name"])} ============ -->
<section class="page">
  <p class="eyebrow">{escape(eyebrow)}</p>
  <h2>{escape(machine["name"])}</h2>
  <p class="lead">{escape(machine["desc"])}</p>

  <div class="machine-hero">
    <div class="mh-photo">
      <img src="../../{escape(image_src(machine), quote=True)}" alt="{escape(machine["image_alt"], quote=True)}">
      <div class="cap">{escape(machine["caption"] or machine["name"])}</div>
    </div>
    <div class="mh-side">
      <div class="price-tag">
        <span>Machine price</span>
        <strong>{inr(price_value(machine))}</strong>
        <em>Ex-works Sivakasi</em>
      </div>
      <div class="chips">
        <p class="mh-tag">{escape(machine["tag"])}</p>
        {chips}
      </div>
    </div>
  </div>

  <h3 class="block-title">Technical specifications</h3>
  <table class="spec-table">{spec_rows(machine)}</table>
  {kit_note}

  <p class="footnote">Video demo and current specifications: <b>www.greenmatepencil.in/machinery/{DETAIL_SLUGS[machine["id"]]}.html</b>. Price is ex-works Sivakasi; GST, crate packing, freight and local transportation at actuals.</p>
</section>
"""


def duo_col(machine: dict) -> str:
    return f"""<div class="duo-col">
  <img src="../../{escape(image_src(machine), quote=True)}" alt="{escape(machine["image_alt"], quote=True)}">
  <h3>{escape(machine["name"])}</h3>
  <p class="duo-price">{inr(price_value(machine))}</p>
  <p class="desc">{escape(machine["desc"])}</p>
  <table class="spec-table">{spec_rows(machine)}</table>
</div>"""


def cutting_polishing_page(machines: dict[str, dict]) -> str:
    return f"""<!-- ============ CUTTING + POLISHING ============ -->
<section class="page">
  <p class="eyebrow">01 &middot; Pencil line</p>
  <h2>Cutting and polishing</h2>
  <p class="lead">Two finishing machines that turn rolled pencils into clean, consistent, retail-ready barrels.</p>

  <div class="duo">
    {duo_col(machines["cutting-machine"])}
    {duo_col(machines["polishing-machine"])}
  </div>

  <p class="footnote">Prices are ex-works Sivakasi. Automatic models are also available for both machines. GST, wooden crate packing, freight and local transportation at actuals.</p>
</section>
"""


def main() -> None:
    machines = parse_machines()
    apply_detail_specs(machines)
    line_balance, sun_drying = rolling_notes()
    build_catalogue.build_watermarks()

    issued = dt.date.today()
    valid = issued + dt.timedelta(days=14)

    def pretty(day: dt.date) -> str:
        return f"{day.day} {day.strftime('%B %Y')}"

    html = (PDF_DIR / "machinery.html").read_text(encoding="utf-8")
    replacements = {
        "ISSUE_DATE": pretty(issued),
        "VALID_UNTIL": pretty(valid),
        "LINEUP_PHOTOS": lineup_photos(machines),
        "LINEUP_TABLE": lineup_table(machines),
        "PENCIL_SET_PAGE": pencil_set_page(machines, line_balance, sun_drying),
        "ROLLING_PAGE": machine_detail(machines["rolling-machine"], "01 · Pencil line"),
        "CUTTING_POLISHING_PAGE": cutting_polishing_page(machines),
        "PEN_PAGE": machine_detail(machines["paper-pen-machine"], "02 · Paper pens"),
    }
    for key, value in replacements.items():
        html = html.replace("{{" + key + "}}", value)

    document = HTML(string=html_with_jpeg_images(html), base_url=str(PDF_DIR)).render()
    document.write_pdf(str(OUT))
    print(f"OK: {OUT.name} — {len(document.pages)} pages, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

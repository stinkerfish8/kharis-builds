#!/usr/bin/env python3
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any

from weasyprint import HTML


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Genera PDF per le ricevute JSON di Kharis Builds.")
    parser.add_argument("--ledger-dir", required=True, type=Path, help="Cartella contenente i JSON delle ricevute.")
    parser.add_argument("--output-dir", required=True, type=Path, help="Cartella di destinazione per i PDF.")
    parser.add_argument("files", nargs="*", type=Path, help="File JSON modificati.")
    return parser.parse_args()


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def format_currency_label(currency: str) -> str:
    curr = currency.strip().lower()
    if curr in {"copper", "copper_mr", "mr"}:
        return "MR"
    if curr in {"silver", "silver_ma", "ma"}:
        return "MA"
    return currency


def render_rows(items: list[dict[str, Any]], currency_label: str) -> str:
    if not items:
        return '<tr><td colspan="7">Nessuna voce registrata.</td></tr>'

    rows: list[str] = []
    for item in items:
        desc = html.escape(str(item.get("description") or item.get("sku") or ""))
        kind = html.escape(str(item.get("kind") or ""))
        qty = int(item.get("qty", 0) or 0)
        batch_size = int(item.get("batch_size", 1) or 1)
        unit_price = item.get("unit_price", 0)
        remainder_qty = int(item.get("remainder_qty", 0) or 0)
        line_total = item.get("line_total", 0)
        item_curr = html.escape(format_currency_label(str(item.get("currency") or currency_label)))

        rows.append(
            "<tr>"
            f"<td>{desc}</td>"
            f"<td>{kind}</td>"
            f'<td class="num">{qty}</td>'
            f'<td class="num">{batch_size}</td>'
            f'<td class="num">{unit_price} {item_curr}</td>'
            f'<td class="num">{remainder_qty}</td>'
            f'<td class="num">{line_total} {item_curr}</td>'
            "</tr>"
        )
    return "\n".join(rows)


def format_time_spent(build: dict[str, Any], currency_label: str) -> str:
    ts = build.get("time_spent") or {}
    hours = int(ts.get("hours", 0) or 0)
    minutes = int(ts.get("minutes", 0) or 0)
    total_hours = ts.get("total_hours", 0)
    labor_total = ts.get("labor_total", 0)
    if hours == 0 and minutes == 0 and not total_hours:
        return "Non registrato"

    if "rate_per_minute" in ts and ts.get("rate_per_minute") is not None:
        rate_label = f"{ts.get('rate_per_minute')} {currency_label}/min"
    else:
        rate_label = f"{ts.get('hourly_rate', 0)} {currency_label}/h"

    return f"{hours}h {minutes}m (tot. {total_hours}h, tariffa {rate_label}, manodopera {labor_total} {currency_label})"


def format_complexity_label(data: dict[str, Any], pricing: dict[str, Any], currency_label: str) -> str:
    comp_id = str(data.get("complexity_id") or "").strip()
    comp = str(data.get("complexity") or "").strip()
    fee_ma = pricing.get("complexity_fee_ma")
    fee_copper = pricing.get("complexity_fee_copper", 0)

    head = f"{comp_id} ({comp})" if comp_id and comp else (comp_id or comp)
    if fee_ma is not None:
        fee = f"{fee_ma} MA ({fee_copper} {currency_label})"
    else:
        fee = f"{fee_copper} {currency_label}"

    return f"{head} — {fee}" if head else fee


def format_total_breakdown(pricing: dict[str, Any], total: Any, currency_label: str) -> str:
    breakdown = pricing.get("total_breakdown") or {}
    ma = breakdown.get("silver_ma")
    mr = breakdown.get("copper_mr")
    if ma is not None and mr is not None:
        return f"{total} {currency_label} ({ma} MA + {mr} MR)"
    return f"{total} {currency_label}"


def build_pdf(json_path: Path, repo_root: Path, output_dir: Path) -> Path | None:
    data = load_json(json_path)
    status = str(data.get("status", "draft")).lower()
    if status not in {"closed", "cancelled"}:
        return None

    template_path = repo_root / "templates" / "kb-receipt.html"
    logo_path = repo_root / "assets" / "logos" / "kb-logo.png"
    html_template = template_path.read_text(encoding="utf-8")

    client = data.get("client") or {}
    build = data.get("build") or {}
    pricing = data.get("pricing") or {}
    internal_job = bool(data.get("internal_job", False))

    raw_currency = str(pricing.get("currency") or data.get("currency") or "copper")
    currency_label = format_currency_label(raw_currency)

    total = 0 if internal_job else pricing.get("total", 0)
    materials_subtotal = pricing.get("materials_subtotal", 0)
    labor_subtotal = pricing.get("labor_subtotal", 0)
    complexity_fee = 0 if internal_job else pricing.get("complexity_fee_copper", 0)
    discount = pricing.get("discount", 0)

    status_map = {
        "closed": ("Chiusa", "badge--closed"),
        "cancelled": ("Annullata", "badge--cancelled"),
    }
    status_label, status_class = status_map[status]

    replacements = {
        "{{id}}": html.escape(str(data.get("id", ""))),
        "{{date}}": html.escape(str(data.get("date", ""))),
        "{{order_type}}": html.escape(str(data.get("order_type", ""))),
        "{{logo_src}}": logo_path.resolve().as_uri(),
        "{{status_label}}": html.escape(status_label),
        "{{status_class}}": html.escape(status_class),
        "{{client_name}}": html.escape(str(client.get("name", ""))),
        "{{client_type}}": html.escape(str(client.get("type", ""))),
        "{{internal_job_label}}": "Sì (costo 0)" if internal_job else "No",
        "{{service_type}}": html.escape(str(data.get("service_type") or "-")),
        "{{complexity_id}}": html.escape(str(data.get("complexity_id") or "-")),
        "{{complexity_label}}": html.escape(format_complexity_label(data, pricing, currency_label)),
        "{{complexity_fee}}": html.escape(str(complexity_fee)),
        "{{build_project}}": html.escape(str(build.get("project") or "-")),
        "{{build_schematic_ref}}": html.escape(str(build.get("schematic_ref") or "-")),
        "{{build_location}}": html.escape(str(build.get("location") or "-")),
        "{{time_spent_label}}": html.escape(format_time_spent(build, currency_label)),
        "{{items_rows}}": render_rows(data.get("items") or [], currency_label),
        "{{materials_subtotal}}": html.escape(str(materials_subtotal)),
        "{{labor_subtotal}}": html.escape(str(labor_subtotal)),
        "{{discount}}": html.escape(str(discount)),
        "{{total}}": html.escape(str(total)),
        "{{total_breakdown_label}}": html.escape(format_total_breakdown(pricing, total, currency_label)),
        "{{currency}}": html.escape(currency_label),
        "{{notes}}": html.escape(str(data.get("notes", ""))),
    }

    rendered = html_template
    for key, value in replacements.items():
        rendered = rendered.replace(key, value)

    output_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(str(data.get("filename") or json_path.name)).stem
    pdf_path = output_dir / f"{stem}.pdf"

    HTML(string=rendered, base_url=str(template_path.parent.resolve())).write_pdf(str(pdf_path))
    return pdf_path


def main() -> None:
    args = parse_args()
    repo_root = Path(__file__).resolve().parent.parent

    candidates: list[Path] = []
    if args.files:
        for f in args.files:
            p = f if f.is_absolute() else (repo_root / f)
            if p.exists() and p.suffix == ".json":
                candidates.append(p)
    else:
        ledger_dir = args.ledger_dir if args.ledger_dir.is_absolute() else (repo_root / args.ledger_dir)
        candidates = sorted(ledger_dir.rglob("*.json"))

    for json_path in candidates:
        build_pdf(json_path, repo_root, args.output_dir)


if __name__ == "__main__":
    main()

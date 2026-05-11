"""Send a daily LomwongCafe sales report to Telegram."""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:  # pragma: no cover - friendly runtime fallback.
    load_dotenv = None

from sales_logger import (
    BANGKOK_TZ,
    DEFAULT_WORKSHEET,
    SALE_HEADERS,
    get_required_env,
    get_worksheet,
)


@dataclass(frozen=True)
class SalesSummary:
    report_date: date
    total_sales: float
    total_quantity: int
    order_count: int
    top_menu: str | None


def parse_report_date(raw: str | None) -> date:
    if raw:
        return date.fromisoformat(raw)
    return datetime.now(BANGKOK_TZ).date() - timedelta(days=1)


def number_from_record(record: dict[str, Any], key: str, default: float = 0) -> float:
    value = record.get(key, default)
    if value in ("", None):
        return default
    if isinstance(value, str):
        value = value.replace(",", "").strip()
    return float(value)


def summarize_sales(records: list[dict[str, Any]], report_date: date) -> SalesSummary:
    target = report_date.isoformat()
    total_sales = 0.0
    total_quantity = 0
    order_count = 0
    menu_totals: dict[str, int] = {}

    for record in records:
        if str(record.get("date", "")).strip() != target:
            continue

        menu = str(record.get("menu", "")).strip()
        quantity = int(number_from_record(record, "quantity"))
        total = number_from_record(record, "total")

        total_sales += total
        total_quantity += quantity
        order_count += 1
        if menu:
            menu_totals[menu] = menu_totals.get(menu, 0) + quantity

    top_menu = None
    if menu_totals:
        top_menu = sorted(menu_totals.items(), key=lambda item: (-item[1], item[0]))[0][0]

    return SalesSummary(
        report_date=report_date,
        total_sales=total_sales,
        total_quantity=total_quantity,
        order_count=order_count,
        top_menu=top_menu,
    )


def format_report(summary: SalesSummary) -> str:
    lines = [
        f"LomwongCafe sales report: {summary.report_date.isoformat()}",
        f"Total sales: {summary.total_sales:,.2f} THB",
        f"Cups/items sold: {summary.total_quantity}",
        f"Rows logged: {summary.order_count}",
    ]
    if summary.top_menu:
        lines.append(f"Top menu: {summary.top_menu}")
    else:
        lines.append("Top menu: no sales logged")
    return "\n".join(lines)


def fetch_sales_records() -> list[dict[str, Any]]:
    worksheet = get_worksheet()
    if not worksheet.row_values(1):
        worksheet.update("A1:F1", [SALE_HEADERS])
    return worksheet.get_all_records()


def send_telegram_message(message: str) -> dict[str, Any]:
    try:
        import requests
    except ModuleNotFoundError as exc:
        raise RuntimeError("Install dependencies first: pip install -r requirements.txt") from exc

    token = get_required_env("TELEGRAM_BOT_TOKEN")
    chat_id = get_required_env("TELEGRAM_CHAT_ID")
    response = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": message},
        timeout=20,
    )
    if not response.ok:
        raise RuntimeError(f"Telegram send failed: {response.status_code} {response.text}")
    return response.json()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Send a daily sales report to Telegram.")
    parser.add_argument("--date", help="Report date in YYYY-MM-DD. Defaults to yesterday Bangkok time.")
    parser.add_argument("--dry-run", action="store_true", help="Print the report without sending Telegram.")
    return parser.parse_args()


def main() -> None:
    if load_dotenv is not None:
        load_dotenv()

    args = parse_args()
    try:
        report_date = parse_report_date(args.date)
        summary = summarize_sales(fetch_sales_records(), report_date)
        message = format_report(summary)
        if args.dry_run:
            print(message)
        else:
            send_telegram_message(message)
            print(f"Sent {DEFAULT_WORKSHEET} report for {report_date.isoformat()}.")
    except Exception as exc:  # noqa: BLE001 - CLI should show a clear error.
        print(f"Morning report failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()

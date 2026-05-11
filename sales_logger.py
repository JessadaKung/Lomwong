"""Append LomwongCafe sales rows to Google Sheets."""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:  # pragma: no cover - friendly runtime fallback.
    load_dotenv = None


BANGKOK_TZ = ZoneInfo("Asia/Bangkok")
DEFAULT_WORKSHEET = "Sales"
SALE_HEADERS = ["timestamp", "date", "menu", "quantity", "unit_price", "total"]
GOOGLE_SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


@dataclass(frozen=True)
class Sale:
    menu: str
    quantity: int
    unit_price: float

    @property
    def total(self) -> float:
        return self.quantity * self.unit_price


def parse_sale_argument(raw: str) -> Sale:
    """Parse CLI shorthand: menu:quantity:unit_price."""
    parts = [part.strip() for part in raw.split(":")]
    if len(parts) != 3:
        raise ValueError('Sale must use "menu:quantity:unit_price", for example "latte:5:65".')
    return validate_sale(menu=parts[0], quantity=parts[1], unit_price=parts[2])


def validate_sale(menu: str, quantity: int | str, unit_price: float | str) -> Sale:
    clean_menu = menu.strip()
    if not clean_menu:
        raise ValueError("Menu must not be empty.")

    try:
        parsed_quantity = int(quantity)
    except (TypeError, ValueError) as exc:
        raise ValueError("Quantity must be an integer.") from exc

    try:
        parsed_price = float(unit_price)
    except (TypeError, ValueError) as exc:
        raise ValueError("Unit price must be a number.") from exc

    if parsed_quantity <= 0:
        raise ValueError("Quantity must be greater than 0.")
    if parsed_price < 0:
        raise ValueError("Unit price must be 0 or greater.")

    return Sale(menu=clean_menu, quantity=parsed_quantity, unit_price=parsed_price)


def build_sale_row(sale: Sale, now: datetime | None = None) -> list[Any]:
    timestamp = now or datetime.now(BANGKOK_TZ)
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=BANGKOK_TZ)
    return [
        timestamp.isoformat(timespec="seconds"),
        timestamp.date().isoformat(),
        sale.menu,
        sale.quantity,
        sale.unit_price,
        sale.total,
    ]


def load_local_env() -> None:
    if load_dotenv is not None:
        load_dotenv()


def get_required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def load_service_account_info() -> dict[str, Any]:
    raw_json = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
    if raw_json:
        try:
            return json.loads(raw_json)
        except json.JSONDecodeError as exc:
            raise RuntimeError("GOOGLE_SERVICE_ACCOUNT_JSON is not valid JSON.") from exc

    credentials_path = (
        os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        or os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")
        or os.getenv("SERVICE_ACCOUNT_FILE")
    )
    if not credentials_path:
        raise RuntimeError(
            "Set GOOGLE_SERVICE_ACCOUNT_JSON or GOOGLE_APPLICATION_CREDENTIALS before running."
        )

    try:
        return json.loads(Path(credentials_path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise RuntimeError(f"Cannot read service account file: {credentials_path}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Service account file is not valid JSON: {credentials_path}") from exc


def get_worksheet():
    try:
        import gspread
        from gspread.exceptions import APIError
        from google.oauth2.service_account import Credentials
    except ModuleNotFoundError as exc:
        raise RuntimeError("Install dependencies first: pip install -r requirements.txt") from exc

    credentials = Credentials.from_service_account_info(load_service_account_info(), scopes=GOOGLE_SCOPES)
    client = gspread.authorize(credentials)
    sheet_id = get_required_env("GOOGLE_SHEET_ID")
    try:
        spreadsheet = client.open_by_key(sheet_id)
    except PermissionError as exc:
        raise RuntimeError(
            "Google Sheets permission denied. Share the spreadsheet with the service account "
            "client_email as Editor."
        ) from exc
    except APIError as exc:
        raise RuntimeError(f"Google Sheets API error while opening spreadsheet: {exc}") from exc
    worksheet_name = os.getenv("GOOGLE_SHEET_WORKSHEET", DEFAULT_WORKSHEET)

    try:
        return spreadsheet.worksheet(worksheet_name)
    except gspread.WorksheetNotFound:
        return spreadsheet.add_worksheet(title=worksheet_name, rows=1000, cols=len(SALE_HEADERS))


def ensure_header(worksheet: Any) -> None:
    first_row = worksheet.row_values(1)
    if first_row != SALE_HEADERS:
        worksheet.update(range_name="A1:F1", values=[SALE_HEADERS])


def append_sale(sale: Sale) -> dict[str, Any]:
    worksheet = get_worksheet()
    ensure_header(worksheet)
    row = build_sale_row(sale)
    worksheet.append_row(row, value_input_option="USER_ENTERED")
    return {
        "ok": True,
        "menu": sale.menu,
        "quantity": sale.quantity,
        "unit_price": sale.unit_price,
        "total": sale.total,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Log one sale to Google Sheets.")
    parser.add_argument(
        "sale",
        nargs="?",
        help='Shortcut format: "menu:quantity:unit_price", for example "latte:5:65".',
    )
    parser.add_argument("--menu", help="Menu name.")
    parser.add_argument("--quantity", type=int, help="Quantity sold.")
    parser.add_argument("--price", type=float, help="Unit price.")
    return parser.parse_args()


def sale_from_args(args: argparse.Namespace) -> Sale:
    if args.sale:
        return parse_sale_argument(args.sale)
    if args.menu is None or args.quantity is None or args.price is None:
        raise ValueError('Use either "menu:quantity:unit_price" or --menu, --quantity, --price.')
    return validate_sale(args.menu, args.quantity, args.price)


def main() -> None:
    load_local_env()
    try:
        sale = sale_from_args(parse_args())
        result = append_sale(sale)
    except Exception as exc:  # noqa: BLE001 - CLI should show a clear error.
        print(f"Sales logging failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    print(
        "Logged sale: "
        f"{result['menu']} x {result['quantity']} @ {result['unit_price']} = {result['total']}"
    )


if __name__ == "__main__":
    main()

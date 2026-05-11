from __future__ import annotations

import unittest
from datetime import date, datetime
from zoneinfo import ZoneInfo

from morning_report import format_report, summarize_sales
from sales_logger import build_sale_row, parse_sale_argument, validate_sale


class SalesLoggerTests(unittest.TestCase):
    def test_parse_sale_argument(self) -> None:
        sale = parse_sale_argument("latte:5:65")

        self.assertEqual(sale.menu, "latte")
        self.assertEqual(sale.quantity, 5)
        self.assertEqual(sale.unit_price, 65)
        self.assertEqual(sale.total, 325)

    def test_validate_rejects_bad_quantity(self) -> None:
        with self.assertRaisesRegex(ValueError, "Quantity must be greater than 0"):
            validate_sale("cocoa", -2, 60)

    def test_build_sale_row_uses_expected_schema(self) -> None:
        sale = validate_sale("thai tea", 3, 55)
        now = datetime(2026, 5, 11, 9, 30, tzinfo=ZoneInfo("Asia/Bangkok"))

        self.assertEqual(
            build_sale_row(sale, now=now),
            ["2026-05-11T09:30:00+07:00", "2026-05-11", "thai tea", 3, 55.0, 165.0],
        )


class MorningReportTests(unittest.TestCase):
    def test_summarize_sales_for_date(self) -> None:
        summary = summarize_sales(
            [
                {
                    "date": "2026-05-10",
                    "menu": "latte",
                    "quantity": 2,
                    "total": 130,
                },
                {
                    "date": "2026-05-10",
                    "menu": "thai tea",
                    "quantity": "3",
                    "total": "165",
                },
                {
                    "date": "2026-05-11",
                    "menu": "cocoa",
                    "quantity": 10,
                    "total": 600,
                },
            ],
            date(2026, 5, 10),
        )

        self.assertEqual(summary.total_sales, 295)
        self.assertEqual(summary.total_quantity, 5)
        self.assertEqual(summary.order_count, 2)
        self.assertEqual(summary.top_menu, "thai tea")

    def test_format_report_handles_empty_day(self) -> None:
        summary = summarize_sales([], date(2026, 5, 10))
        report = format_report(summary)

        self.assertIn("2026-05-10", report)
        self.assertIn("Total sales: 0.00 THB", report)
        self.assertIn("Top menu: no sales logged", report)


if __name__ == "__main__":
    unittest.main()

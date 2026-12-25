"""The balance sheet as a CSV file (BAL-8)."""

from __future__ import annotations

import csv
import io

from khetsetu_shared.contracts.report import BalanceReport

HEADER = ["Group", "Name", "Expense", "Income", "Profit", "Result"]
TOTAL_GROUP = "Total"


def report_to_csv(report: BalanceReport) -> str:
    """Return the report as CSV text: one row per crop, field and season, then the totals."""
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(HEADER)
    for group, lines in (
        ("Crop", report.by_crop),
        ("Field", report.by_field),
        ("Season", report.by_season),
    ):
        for line in lines:
            writer.writerow(
                [group, line.label, line.expense, line.income, line.profit, line.result.value]
            )
    writer.writerow(
        [
            TOTAL_GROUP,
            "",
            report.total_expense,
            report.total_income,
            report.profit,
            report.result.value,
        ]
    )
    return output.getvalue()

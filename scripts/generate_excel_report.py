#!/usr/bin/env python3
"""
generate_excel_report.py — Build a formatted Excel test report from test records.

Usage:
    python generate_excel_report.py --input results.json --output test_report.xlsx

Input JSON schema (array of records):
[
  {
    "id": "LOGIN-N-01",
    "title": "Wrong password",
    "feature": "Login",
    "category": "Negative",          # Happy | Negative | Boundary | Security | UI
    "type": "Manual",                # Manual | Automated
    "preconditions": "User exists",
    "steps": "1. Enter valid email\n2. Enter wrong password\n3. Submit",
    "test_data": "valid@x.com / badpass",
    "expected": "Error 'Invalid credentials'; no redirect; 401",
    "actual": "",                    # filled after a run; empty if not run
    "status": "Not Run",             # Pass | Fail | Blocked | Not Run
    "priority": "High"               # High | Medium | Low
  }
]

Produces a workbook with:
  - "Summary" sheet: counts by status, by feature, by category
  - "Test Cases" sheet: full detail, color-coded status, frozen header, autofilter

Self-contained: only requires openpyxl (pip install openpyxl --break-system-packages).
"""
import argparse
import json
import sys
from collections import Counter, defaultdict

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    sys.exit("openpyxl not installed. Run: pip install openpyxl --break-system-packages")

STATUS_FILL = {
    "Pass":    "C6EFCE",
    "Fail":    "FFC7CE",
    "Blocked": "FFEB9C",
    "Not Run": "F2F2F2",
}
STATUS_FONT = {
    "Pass":    "006100",
    "Fail":    "9C0006",
    "Blocked": "9C6500",
    "Not Run": "808080",
}
HEADER_FILL = "0B3254"  # navy
HEADER_FONT = "FFFFFF"

COLUMNS = [
    ("id", "ID", 14),
    ("feature", "Feature", 16),
    ("category", "Category", 12),
    ("type", "Type", 11),
    ("title", "Title", 30),
    ("preconditions", "Preconditions", 22),
    ("steps", "Steps", 40),
    ("test_data", "Test Data", 22),
    ("expected", "Expected Result", 34),
    ("actual", "Actual Result", 30),
    ("status", "Status", 11),
    ("priority", "Priority", 10),
]

thin = Side(style="thin", color="D9D9D9")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)


def load_records(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        sys.exit("Input JSON must be an array of test records.")
    return data


def write_detail_sheet(wb, records):
    ws = wb.active
    ws.title = "Test Cases"

    # header
    for col_idx, (_, label, width) in enumerate(COLUMNS, start=1):
        c = ws.cell(row=1, column=col_idx, value=label)
        c.fill = PatternFill("solid", fgColor=HEADER_FILL)
        c.font = Font(bold=True, color=HEADER_FONT)
        c.alignment = Alignment(vertical="center", horizontal="left")
        c.border = BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    for r, rec in enumerate(records, start=2):
        status = rec.get("status", "Not Run")
        for col_idx, (key, _, _) in enumerate(COLUMNS, start=1):
            val = rec.get(key, "")
            c = ws.cell(row=r, column=col_idx, value=val)
            c.alignment = Alignment(vertical="top", wrap_text=True)
            c.border = BORDER
            if key == "status":
                c.fill = PatternFill("solid", fgColor=STATUS_FILL.get(status, "F2F2F2"))
                c.font = Font(bold=True, color=STATUS_FONT.get(status, "808080"))

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUMNS))}{len(records) + 1}"
    return ws


def write_summary_sheet(wb, records):
    ws = wb.create_sheet("Summary", 0)
    by_status = Counter(r.get("status", "Not Run") for r in records)
    by_feature = defaultdict(Counter)
    for r in records:
        by_feature[r.get("feature", "—")][r.get("status", "Not Run")] += 1
    by_category = Counter(r.get("category", "—") for r in records)

    def header(cell, text):
        cell.value = text
        cell.font = Font(bold=True, size=12, color=HEADER_FONT)
        cell.fill = PatternFill("solid", fgColor=HEADER_FILL)

    ws["A1"].value = "Test Report Summary"
    ws["A1"].font = Font(bold=True, size=16, color=HEADER_FILL)
    ws["A2"].value = f"Total test cases: {len(records)}"
    ws["A2"].font = Font(size=11)

    # Status breakdown
    header(ws["A4"], "By Status"); header(ws["B4"], "Count")
    row = 5
    for st in ["Pass", "Fail", "Blocked", "Not Run"]:
        ws.cell(row=row, column=1, value=st)
        cnt = ws.cell(row=row, column=2, value=by_status.get(st, 0))
        ws.cell(row=row, column=1).fill = PatternFill("solid", fgColor=STATUS_FILL[st])
        cnt.fill = PatternFill("solid", fgColor=STATUS_FILL[st])
        row += 1

    # Pass rate
    executed = by_status.get("Pass", 0) + by_status.get("Fail", 0)
    pass_rate = (by_status.get("Pass", 0) / executed * 100) if executed else 0
    ws.cell(row=row + 1, column=1, value="Pass rate (of executed)")
    ws.cell(row=row + 1, column=2, value=f"{pass_rate:.0f}%").font = Font(bold=True)

    # Category breakdown
    start = row + 3
    header(ws.cell(row=start, column=1), "By Category")
    header(ws.cell(row=start, column=2), "Count")
    for i, (cat, cnt) in enumerate(sorted(by_category.items()), start=1):
        ws.cell(row=start + i, column=1, value=cat)
        ws.cell(row=start + i, column=2, value=cnt)

    # Feature breakdown
    fstart = start + len(by_category) + 3
    header(ws.cell(row=fstart, column=1), "By Feature")
    header(ws.cell(row=fstart, column=2), "Pass")
    header(ws.cell(row=fstart, column=3), "Fail")
    header(ws.cell(row=fstart, column=4), "Other")
    for i, (feat, counter) in enumerate(sorted(by_feature.items()), start=1):
        other = sum(v for k, v in counter.items() if k not in ("Pass", "Fail"))
        ws.cell(row=fstart + i, column=1, value=feat)
        ws.cell(row=fstart + i, column=2, value=counter.get("Pass", 0))
        ws.cell(row=fstart + i, column=3, value=counter.get("Fail", 0))
        ws.cell(row=fstart + i, column=4, value=other)

    for col, width in [("A", 28), ("B", 12), ("C", 12), ("D", 12)]:
        ws.column_dimensions[col].width = width


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", default="test_report.xlsx")
    args = ap.parse_args()

    records = load_records(args.input)
    wb = Workbook()
    write_detail_sheet(wb, records)
    write_summary_sheet(wb, records)
    wb.save(args.output)
    print(f"Wrote {len(records)} test cases to {args.output}")


if __name__ == "__main__":
    main()

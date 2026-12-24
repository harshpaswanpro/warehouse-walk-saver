"""The Excel pack a shift lead would open."""

import datetime as dt
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

HEAD, TYPE = PatternFill("solid", fgColor="141414"), PatternFill("solid", fgColor="FFF1B8")
STAMP = dt.datetime(2026, 12, 25)


def _table(ws, top: int, names: list[str], rows: list[list], widths: list[int], formats: dict[int, str] | None = None) -> None:
    for i, (n, w) in enumerate(zip(names, widths, strict=True), 1):
        cell = ws.cell(top, i, n)
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), HEAD
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(i)].width = w
    for r, row in enumerate(rows, top + 1):
        for i, v in enumerate(row, 1):
            cell = ws.cell(r, i, v)
            if formats and i in formats:
                cell.number_format = formats[i]


def workbook(result: dict, day: str, rows: list[dict], path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Savings"
    ws["A1"], ws["A2"] = "What a shift could save", "Change the yellow cells. They are examples, not facts about any warehouse."
    ws["A1"].font = Font(bold=True, size=14)
    inputs = [("Carts a day", 50), ("Minutes one cart run takes today", 20), ("Share of that time spent walking", 0.5), ("Working days a month", 25)]
    for i, (n, v) in enumerate(inputs, 4):
        ws.cell(i, 1, n)
        c = ws.cell(i, 2, v)
        c.fill = TYPE
    ws["B6"].number_format = "0%"
    guard = DataValidation(type="decimal", operator="between", formula1="0", formula2="1", showErrorMessage=True, error="Enter a share between 0% and 100%")
    guard.add("B6")
    ws.add_data_validation(guard)
    s = result["saving"]
    ws["A9"], ws["B9"] = "Walking saved: best walking order", s["sorted"]
    ws["A10"], ws["B10"] = "Walking saved: order and grouping", s["both"]
    ws["A12"], ws["B12"] = "Hours saved a month: best walking order", "=B4*B5*B6*B7*B9/60"
    ws["A13"], ws["B13"] = "Hours saved a month: order and grouping", "=B4*B5*B6*B7*B10/60"
    for c in ("B9", "B10"):
        ws[c].number_format = "0.0%"
    for c in ("B12", "B13"):
        ws[c].number_format, ws[c].font = "0", Font(bold=True)
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 44, 14

    ws = wb.create_sheet("Cart lists")
    ws["A1"] = f"New cart lists for {day}, in walking order"
    ws["A1"].font = Font(bold=True, size=14)
    names = ["New cart", "Step", "Shelf", "Item / size", "Pairs", "Order", "Old cart", "Scanned?"]
    _table(ws, 3, names, [[*r.values(), ""] for r in rows], [10, 7, 12, 18, 8, 12, 10, 11])
    done = DataValidation(type="list", formula1='"Yes,Short,Wrong item"', allow_blank=True)
    done.add(f"H4:H{3 + len(rows)}")
    ws.add_data_validation(done)
    ws.freeze_panes = "A4"
    ws.auto_filter.ref = f"A3:H{3 + len(rows)}"

    ws = wb.create_sheet("Test days")
    n = len(result["daily"])
    body = [[d["day"], d["carts"], d["listed"], d["sorted"], d["grouped"], f"=1-E{r}/C{r}"] for r, d in enumerate(result["daily"], 2)]
    body.append(["All days", *(f"=SUM({c}2:{c}{n + 1})" for c in "BCDE"), f"=1-E{n + 2}/C{n + 2}"])
    _table(ws, 1, ["Day", "Carts", "As written", "Best order", "Best order and grouped", "Saved"], body, [13, 9, 13, 13, 16, 9], {3: "#,##0", 4: "#,##0", 5: "#,##0", 6: "0.0%"})
    ws.freeze_panes = "A2"

    ws = wb.create_sheet("What if")
    rows_ = [[g["carts_together"], g["saving"], g["carts"], g["median_wait_min"], g["p90_wait_min"]] for g in result["groups"]]
    _table(
        ws, 1, ["Carts planned together", "Walking saved", "Carts needed", "Typical extra wait, min", "Wait for 9 in 10 carts, up to min"], rows_, [18, 14, 12, 16, 20], {2: "0.0%"}
    )
    rows_ = [[f"{s['start'][0]}, {s['start'][1]}", s["sorted"], s["both"], s["busiest"]] for s in result["starts"]]
    _table(
        ws,
        8,
        ["Carts start at (map x, y)", "Best order saves", "Order and grouping save", "Best-sellers to the front saves"],
        rows_,
        [24, 14, 14, 18],
        {2: "0.0%", 3: "0.0%", 4: "0.0%"},
    )
    ws.column_dimensions["E"].width = 20
    wb.properties.created = wb.properties.modified = STAMP
    wb.properties.creator = "warehouse-walk-saver"
    wb.save(path)

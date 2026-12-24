import json
import re

import pytest
from conftest import ROOT
from openpyxl import load_workbook

from walksaver import checks, picks, study, walk


@pytest.fixture(scope="module")
def result():
    return json.loads((ROOT / "reports" / "results.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def page():
    text = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    start = text.index("const D=") + 8
    return json.JSONDecoder().raw_decode(text[start:])[0]


def test_saved_results_pass_the_checks(result, cfg):
    assert len(checks.run(result, cfg)) == 9


def test_checks_catch_a_broken_result(result, cfg):
    bad = json.loads(json.dumps(result))
    bad["daily"][0]["grouped"] = bad["daily"][0]["sorted"] + 1
    with pytest.raises(ValueError, match="longer"):
        checks.run(bad, cfg)


def test_two_days_rerun_to_the_saved_numbers(result, cfg):
    small = {**cfg, "group": {"carts_together": 20, "also_try": []}, "floor": {**cfg["floor"], "other_starts": []}}
    again = study.run(ROOT, small, workers=1, only_days=2)
    assert again["daily"] == result["daily"][:2]


def test_shelf_moves_never_see_the_test_days(every, cfg):
    study._setup(str(ROOT), cfg)
    before = sum(len({x.shelf for x in c.lines if x.shelf}) for c in every if c.day < cfg["study"]["test_from"])
    assert sum(study._state["seen"].values()) == before


def test_page_block_matches_the_pick_lists(page, every, floor):
    by_number = {c.number: c for c in every}
    for old in page["old"]:
        stops = picks.stops(by_number[old["no"]], floor)
        assert old["walk"] == walk.length(stops, floor.d)
    assert sum(n for c in page["old"] for _, _, n in c["lines"]) == sum(n for c in page["new"] for _, _, n in c["lines"])
    assert all(sum(n for _, _, n in c["lines"]) <= page["pairs"] for c in page["new"])


def test_excel_pack_formulas_point_at_the_right_rows(result):
    wb = load_workbook(ROOT / "reports" / "shift_pack.xlsx")
    assert wb.sheetnames == ["Savings", "Cart lists", "Test days", "What if"]
    ws, n = wb["Test days"], len(result["daily"])
    assert ws.cell(n + 2, 3).value == f"=SUM(C2:C{n + 1})"
    assert sum(ws.cell(r, 3).value for r in range(2, n + 2)) == result["walk"]["listed"]


def test_readme_quotes_the_saved_numbers(result):
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    s = result["saving"]
    for number in (f"{100 * s['both']:.0f}%", f"{100 * s['sorted']:.0f}%", f"{-100 * s['busiest']:.0f}%", f"{result['carts']:,}"):
        assert re.search(re.escape(number), text), number

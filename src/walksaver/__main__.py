"""Command line: walksaver extract | study | report | plan"""

import argparse
import json
import logging
from pathlib import Path

import yaml

from . import charts, checks, picks, plan, reports, site, study
from .floor import Floor, load_shelves

log = logging.getLogger("walksaver")


def report(root: Path, cfg: dict) -> None:
    result = json.loads((root / "reports" / "results.json").read_text(encoding="utf-8"))
    log.info("checks: %d passed", len(checks.run(result, cfg)))
    for folder in ("assets", "docs"):
        (root / folder).mkdir(exist_ok=True)
    floor = Floor(load_shelves(root / "data" / "shelves.csv"), cfg["floor"])
    every = picks.load(root / "data" / "picks.csv.gz")
    day = max(c.day for c in every if c.day < max(c.day for c in every))
    rows = plan.plan([c for c in every if c.day == day], floor, cfg)
    plan.write(rows, root / "reports" / "cart_lists.csv")
    reports.workbook(result, day, rows, root / "reports" / "shift_pack.xlsx")
    charts.ideas(result, root / "assets" / "ideas.png")
    charts.days(result, root / "assets" / "days.png")
    site.build(result, every, floor, cfg, root / "docs" / "index.html")
    s = result["saving"]
    log.info("walking saved: %.1f%% from order, %.1f%% with grouping", 100 * s["sorted"], 100 * s["both"])


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(prog="walksaver", description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="project folder")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("extract", help="make the two data tables from the published files").add_argument("raw", type=Path)
    sub.add_parser("study", help="replay the test days, about a minute").add_argument("--workers", type=int)
    sub.add_parser("report", help="write the Excel pack, charts and page")
    one = sub.add_parser("plan", help="write new cart lists for one day")
    one.add_argument("day", help="for example 2023-10-18")
    one.add_argument("--picks", type=Path, help="your own pick list file")
    one.add_argument("--shelves", type=Path, help="your own shelf map")
    one.add_argument("--out", type=Path, default=Path("cart_lists.csv"))
    args = parser.parse_args()
    root = args.root

    if args.command == "extract":
        from .extract import extract

        print(extract(args.raw, root / "data"))
        return
    cfg = yaml.safe_load((root / "config.yml").read_text(encoding="utf-8"))
    if args.command == "study":
        result = study.run(root, cfg, args.workers)
        checks.run(result, cfg)
        (root / "reports").mkdir(exist_ok=True)
        (root / "reports" / "results.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
        log.info("walking saved: %.1f%%", 100 * result["saving"]["both"])
    elif args.command == "report":
        report(root, cfg)
    else:
        floor = Floor(load_shelves(args.shelves or root / "data" / "shelves.csv"), cfg["floor"])
        day = [c for c in picks.load(args.picks or root / "data" / "picks.csv.gz") if c.day == args.day]
        if not day:
            parser.error(f"no carts on {args.day}")
        rows = plan.plan(day, floor, cfg)
        plan.write(rows, args.out)
        print(f"{len(day)} carts became {len({r['new_cart'] for r in rows})}, written to {args.out}")


if __name__ == "__main__":
    main()

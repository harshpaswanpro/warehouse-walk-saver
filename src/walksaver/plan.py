"""Tomorrow's cart lists: grouped, and written in walking order."""

import csv
from pathlib import Path

from . import carts as grouping
from . import walk
from .floor import Floor
from .picks import Cart, parts
from .study import chunks

COLUMNS = ["new_cart", "step", "shelf", "item", "pairs", "order", "old_cart"]


def plan(carts: list[Cart], floor: Floor, cfg: dict) -> list[dict]:
    """One row per pick. Picks off the map come last, with no step number."""
    unknown = sorted({x.shelf for c in carts for x in c.lines if x.shelf and x.shelf not in floor.at})
    if unknown:
        raise ValueError(f"shelves missing from the map: {', '.join(unknown[:5])}")
    rows, number = [], 0
    for block in chunks(carts, cfg["group"]["carts_together"]):
        for made in grouping.regroup([parts(c, floor) for c in block], floor.d, cfg["cart"]["pairs"]):
            number += 1
            rank = {0: 0} | {s: i for i, s in enumerate(walk.shortest(grouping.union(made), floor.d), 1)}
            lines = [(rank[floor.at[shelf]] if shelf else 10**6, shelf, item, pairs, part) for part in made for item, shelf, pairs in part.lines]
            lines.sort(key=lambda x: (x[0], x[1], x[2], x[4].order))
            steps: dict[str, int] = {}
            for _, shelf, item, pairs, part in lines:
                step = steps.setdefault(shelf, len(steps) + 1) if shelf else ""
                rows.append(dict(zip(COLUMNS, (number, step, shelf, item, pairs, part.order or "", part.cart), strict=True)))
    return rows


def write(rows: list[dict], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

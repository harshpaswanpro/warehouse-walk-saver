"""Put one real half-shift into the page. One file, no libraries, works offline."""

import json
from collections import Counter
from importlib.resources import files
from pathlib import Path

from . import carts as grouping
from . import picks, shelves, walk
from .floor import Floor
from .study import chunks


def typical_block(carts: list[picks.Cart], floor: Floor, cfg: dict, result: dict) -> tuple[list[picks.Cart], list]:
    """The block of carts whose two savings are closest to the savings over all test days."""
    size, cost = cfg["group"]["carts_together"], grouping.Costs(floor.d)
    aim, found = result["saving"], None
    days: dict[str, list[picks.Cart]] = {}
    for c in carts:
        days.setdefault(c.day, []).append(c)
    for day in sorted(days)[:24]:
        for block in chunks(days[day], size):
            if len(block) < size or any(not picks.stops(c, floor) for c in block):
                continue
            listed = sum(walk.length(picks.stops(c, floor), floor.d) for c in block)
            own = sum(cost(frozenset(picks.stops(c, floor))) for c in block)
            if abs(1 - own / listed - aim["sorted"]) > 0.02:
                continue
            made = grouping.regroup([picks.parts(c, floor) for c in block], floor.d, cfg["cart"]["pairs"])
            both = 1 - sum(cost(grouping.union(m)) for m in made) / listed
            gap = abs(both - aim["both"])
            if len(made) <= size and (found is None or gap < found[0]):
                found = (gap, block, made)
    if found is None:
        raise ValueError("no block of carts looks like the average")
    return found[1], found[2]


def build(result: dict, every: list[picks.Cart], floor: Floor, cfg: dict, path: Path) -> None:
    after = [c for c in every if c.day >= cfg["study"]["test_from"]]
    block, made = typical_block(after, floor, cfg, result)
    names = list(floor.shelves)
    index = {n: i for i, n in enumerate(names)}
    items = sorted({x.item for c in block for x in c.lines})
    item = {n: i for i, n in enumerate(items)}

    seen: dict[str, int] = dict.fromkeys(names, 0)
    for c in every:
        if c.day < cfg["study"]["test_from"]:
            for s in {x.shelf for x in c.lines if x.shelf}:
                seen[s] += 1
    moved = shelves.busiest_first(Counter(seen), floor, [n for n in names if floor.shelves[n].used])
    best = lambda stops: walk.length(walk.shortest(stops, floor.d), floor.d)  # noqa: E731

    def lines(rows):
        return [[index[s] if s else -1, item[i], n] for i, s, n in rows]

    old = [
        {"no": c.number, "lines": lines([(x.item, x.shelf, x.pairs) for x in c.lines]), "walk": walk.length(picks.stops(c, floor), floor.d), "best": best(picks.stops(c, floor))}
        for c in block
    ]
    new = []
    for load in made:
        order = {p: i for i, p in enumerate(walk.shortest(grouping.union(load), floor.d))}
        rows = sorted((x for part in load for x in part.lines if x[1]), key=lambda x: (order.get(floor.at[x[1]], -1), x[1]))
        new.append({"from": sorted({part.cart for part in load}), "lines": lines(rows), "walk": best(grouping.union(load))})
    data = {
        "floor": cfg["floor"],
        "shelves": [[s.name, s.x, s.y, s.level, int(s.used), seen[s.name]] for s in floor.shelves.values()],
        "moved": [index[moved[n]] if n in moved else i for i, n in enumerate(names)],
        "items": items,
        "day": block[0].day,
        "pairs": cfg["cart"]["pairs"],
        "old": old,
        "new": new,
        "movedWalk": sum(best(picks.stops(c, floor, moved)) for c in block),
        "result": {k: result[k] for k in ("days", "carts", "saving", "groups", "starts", "exact", "why")},
    }
    page = files("walksaver").joinpath("site.html").read_text(encoding="utf-8")
    mark = "/*DATA*/null"
    if page.count(mark) != 1:
        raise ValueError("the page template has lost its data mark")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page.replace(mark, json.dumps(data, separators=(",", ":")).replace("</", "<\\/")), encoding="utf-8", newline="\n")

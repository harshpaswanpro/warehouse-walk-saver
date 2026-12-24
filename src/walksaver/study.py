"""Replay real cart runs under each idea and add up the walking."""

import logging
import os
import random
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from itertools import islice
from pathlib import Path
from statistics import median

from . import carts as grouping
from . import floor as flooring
from . import picks, shelves, walk

log = logging.getLogger("walksaver")
_state: dict = {}


def chunks(items: list, size: int):
    it = iter(items)
    while part := list(islice(it, size)):
        yield part


def _setup(root: str, cfg: dict) -> None:
    root_ = Path(root)
    found = flooring.load_shelves(root_ / "data" / "shelves.csv")
    every = picks.load(root_ / "data" / "picks.csv.gz")
    days = defaultdict(list)
    seen: Counter = Counter()
    for c in every:
        if c.day >= cfg["study"]["test_from"]:
            days[c.day].append(c)
        else:
            seen.update({x.shelf for x in c.lines if x.shelf})
    _state.update(cfg=cfg, shelves=found, days=dict(days), seen=seen, floors={})


def _floor(start: tuple[int, int]) -> tuple[flooring.Floor, dict[str, str]]:
    if start not in _state["floors"]:
        f = flooring.Floor(_state["shelves"], _state["cfg"]["floor"], start)
        used = [s.name for s in _state["shelves"] if s.used]
        _state["floors"][start] = (f, shelves.busiest_first(_state["seen"], f, used))
    return _state["floors"][start]


def _spread(day: list[picks.Cart], f: flooring.Floor, moved: dict | None) -> list[int]:
    """Places visited, their distance from the start, and how many aisles each cart must enter."""
    trips = [set(picks.stops(c, f, moved)) for c in day]
    return [sum(map(len, trips)), sum(f.d[0][s] for t in trips for s in t), sum(len({f.points[s][1] for s in t}) for t in trips)]


def _group(day: list[picks.Cart], f: flooring.Floor, size: int, moved: dict | None = None) -> dict:
    cap, total, count, waits = _state["cfg"]["cart"]["pairs"], 0, 0, []
    cost = grouping.Costs(f.d)
    for block in chunks(day, size):
        made = grouping.regroup([picks.parts(c, f, moved) for c in block], f.d, cap)
        total += sum(cost(grouping.union(m)) for m in made)
        count += len(made)
        at = [datetime.fromisoformat(c.planned_at) for c in block]
        waits += [(max(at) - t).total_seconds() / 60 for t in at]
    return {"walk": total, "carts": count, "waits": waits}


def _day(job: tuple[str, tuple[int, int], tuple[int, ...], bool]) -> dict:
    name, start, sizes, both = job
    f, moved = _floor(start)
    day = _state["days"][name]
    best = lambda s: walk.length(walk.shortest(s, f.d), f.d)  # noqa: E731
    out = {
        "day": name,
        "start": start,
        "carts": len(day),
        "listed": sum(walk.length(picks.stops(c, f), f.d) for c in day),
        "sorted": sum(best(picks.stops(c, f)) for c in day),
        "busiest": sum(best(picks.stops(c, f, moved)) for c in day),
        "grouped": {s: _group(day, f, s) for s in sizes},
        "why": [_spread(day, f, None), _spread(day, f, moved)],
    }
    if both:
        out["busiest_grouped"] = _group(day, f, sizes[0], moved)
    return out


def _exact_gap(cfg: dict) -> dict:
    """How often the quick route equals the true shortest one, on small real carts."""
    f, _ = _floor(tuple(cfg["floor"]["start"]))
    every = [frozenset(picks.stops(c, f)) for d in _state["days"].values() for c in d]
    small = [s for s in every if 5 <= len(s) <= 9]
    sample = random.Random(cfg["study"]["seed"]).sample(small, min(200, len(small)))
    pairs = [(walk.length(walk.shortest(s, f.d), f.d), walk.exact(s, f.d)) for s in sample]
    return {"carts": len(pairs), "same": sum(a == b for a, b in pairs), "extra": sum(a for a, _ in pairs) / sum(b for _, b in pairs) - 1}


def _interval(days: list[dict], top, bottom, cfg: dict) -> list[float]:
    """Range of the saving when whole days are drawn again at random."""
    rnd, out = random.Random(cfg["study"]["seed"]), []
    a, b = [top(d) for d in days], [bottom(d) for d in days]
    for _ in range(cfg["study"]["bootstrap"]):
        k = rnd.choices(range(len(days)), k=len(days))
        out.append(1 - sum(a[i] for i in k) / sum(b[i] for i in k))
    out.sort()
    return [out[int(len(out) * 0.025)], out[int(len(out) * 0.975) - 1]]


def run(root: Path, cfg: dict, workers: int | None = None, only_days: int | None = None) -> dict:
    _setup(str(root), cfg)
    names = sorted(_state["days"])[:only_days]
    main = tuple(cfg["floor"]["start"])
    size = cfg["group"]["carts_together"]
    jobs = [(n, main, (size, *cfg["group"]["also_try"]), True) for n in names]
    jobs += [(n, tuple(s), (size,), False) for s in cfg["floor"]["other_starts"] for n in names]
    jobs.sort(key=lambda j: -len(j[2]) * len(_state["days"][j[0]]))
    workers = workers or max(1, min(6, (os.cpu_count() or 2) // 2))
    log.info("replaying %d days with %d workers", len(names), workers)
    if workers == 1:
        done = [_day(j) for j in jobs]
    else:
        with ProcessPoolExecutor(workers, initializer=_setup, initargs=(str(root), cfg)) as pool:
            done = list(pool.map(_day, jobs))
    by_start = defaultdict(list)
    for d in sorted(done, key=lambda d: d["day"]):
        by_start[d["start"]].append(d)

    def total(days, pick):
        return sum(pick(d) for d in days)

    days = by_start[main]
    listed = total(days, lambda d: d["listed"])
    sorted_ = total(days, lambda d: d["sorted"])
    grouped = total(days, lambda d: d["grouped"][size]["walk"])
    result = {
        "days": len(days),
        "carts": total(days, lambda d: d["carts"]),
        "walk": {
            "listed": listed,
            "sorted": sorted_,
            "grouped": grouped,
            "busiest": total(days, lambda d: d["busiest"]),
            "busiest_grouped": total(days, lambda d: d["busiest_grouped"]["walk"]),
        },
        "saving": {
            "sorted": 1 - sorted_ / listed,
            "sorted_range": _interval(days, lambda d: d["sorted"], lambda d: d["listed"], cfg),
            "both": 1 - grouped / listed,
            "both_range": _interval(days, lambda d: d["grouped"][size]["walk"], lambda d: d["listed"], cfg),
            "busiest": 1 - total(days, lambda d: d["busiest"]) / sorted_,
            "busiest_range": _interval(days, lambda d: d["busiest"], lambda d: d["sorted"], cfg),
        },
        "groups": [],
        "starts": [],
        "daily": [{"day": d["day"], "carts": d["carts"], "listed": d["listed"], "sorted": d["sorted"], "grouped": d["grouped"][size]["walk"]} for d in days],
    }
    for s in sorted((size, *cfg["group"]["also_try"])):
        waits = sorted(w for d in days for w in d["grouped"][s]["waits"])
        result["groups"].append(
            {
                "carts_together": s,
                "saving": 1 - total(days, lambda d, s=s: d["grouped"][s]["walk"]) / listed,
                "carts": total(days, lambda d, s=s: d["grouped"][s]["carts"]),
                "median_wait_min": median(waits),
                "p90_wait_min": waits[int(len(waits) * 0.9)],
            }
        )
    for start, ds in by_start.items():
        base, own = total(ds, lambda d: d["listed"]), total(ds, lambda d: d["sorted"])
        result["starts"].append(
            {
                "start": list(start),
                "sorted": 1 - own / base,
                "both": 1 - total(ds, lambda d: d["grouped"][size]["walk"]) / base,
                "busiest": 1 - total(ds, lambda d: d["busiest"]) / own,
            }
        )
    places = [[total(days, lambda d, a=a, b=b: d["why"][a][b]) for b in range(3)] for a in range(2)]
    result["why"] = {
        "aisles_a_cart": [p[2] / result["carts"] for p in places],
        "distance_from_start": [p[1] / p[0] for p in places],
    }
    result["exact"] = _exact_gap(cfg)
    return result

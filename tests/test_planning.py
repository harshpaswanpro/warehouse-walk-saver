from collections import Counter

import pytest

from walksaver import carts, picks, plan, shelves, study


def pairs_by_line(rows):
    out = Counter()
    for r in rows:
        out[r["old_cart"], r["order"] or 0, r["item"], r["shelf"]] += r["pairs"]
    return out


@pytest.fixture(scope="module")
def day(every):
    return [c for c in every if c.day == "2023-10-18"]


@pytest.fixture(scope="module")
def rows(day, floor, cfg):
    return plan.plan(day, floor, cfg)


def test_nothing_is_lost_or_added(day, rows):
    before = Counter()
    for c in day:
        for x in c.lines:
            before[c.number, x.order, x.item, x.shelf] += x.pairs
    assert pairs_by_line(rows) == before


def test_no_cart_is_overloaded_unless_it_already_was(day, rows, cfg):
    old = {(c.number, p): n for c in day for p, n in Counter({x.order: 0 for x in c.lines}).items()}
    assert old
    load, made_of = Counter(), {}
    for r in rows:
        load[r["new_cart"]] += r["pairs"]
        made_of.setdefault(r["new_cart"], set()).add((r["old_cart"], r["order"]))
    for cart, n in load.items():
        whole_old_cart = len({c for c, _ in made_of[cart]}) == 1
        assert n <= cfg["cart"]["pairs"] or whole_old_cart


def test_an_order_part_stays_on_one_cart(rows):
    where = {}
    for r in rows:
        where.setdefault((r["old_cart"], r["order"]), set()).add(r["new_cart"])
    assert all(len(v) == 1 for v in where.values())


def test_regrouping_never_walks_further(every, floor, cfg):
    sample = [c for c in every if c.day == "2023-09-05"][:40]
    cost = carts.Costs(floor.d)
    for block in study.chunks(sample, 10):
        old = [picks.parts(c, floor) for c in block]
        new = carts.regroup(old, floor.d, cfg["cart"]["pairs"])
        assert sum(cost(carts.union(c)) for c in new) <= sum(cost(carts.union(c)) for c in old)


def test_moving_shelves_uses_every_shelf_once(floor):
    names = [s.name for s in floor.shelves.values() if s.used]
    visits = Counter({n: i for i, n in enumerate(names)})
    moved = shelves.busiest_first(visits, floor, names)
    assert sorted(moved.values()) == sorted(names)
    nearest = min(names, key=lambda s: (floor.d[0][floor.at[s]], s))
    assert moved[names[-1]] == nearest


def test_bad_files_are_refused(tmp_path, floor, cfg):
    f = tmp_path / "p.csv"
    f.write_text("cart,item\n1,a\n")
    with pytest.raises(ValueError, match="missing columns"):
        picks.load(f)
    f.write_text("cart,planned_at,order,item,shelf,pairs\n1,2023-01-01 08:00,5,a,H-06-21,0\n")
    with pytest.raises(ValueError, match="line 2"):
        picks.load(f)
    f.write_text("cart,planned_at,order,item,shelf,pairs\n1,2023-01-01 08:00,5,a,NOWHERE,1\n")
    with pytest.raises((ValueError, KeyError)):
        plan.plan(picks.load(f), floor, cfg)

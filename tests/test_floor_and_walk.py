import random

import pytest

from walksaver import walk
from walksaver.floor import Floor, Shelf


def test_distance_by_hand(floor):
    assert floor.distance((100, 631), (300, 631)) == 200
    # 303 across to the middle corridor, two aisles up, then 53 across
    assert floor.distance((100, 631), (350, 841)) == min(34 + 210 + 284, 303 + 210 + 53)


def test_right_corridor_is_closed_near_the_first_aisles(floor):
    assert floor.turn((600, 511), (650, 631)) == 403
    assert floor.turn((600, 631), (650, 751)) == 686


def test_distances_are_symmetric_and_have_no_shortcuts(floor):
    rnd = random.Random(1)
    n = len(floor.points)
    for _ in range(3000):
        a, b, c = (rnd.randrange(n) for _ in range(3))
        assert floor.d[a][b] == floor.d[b][a]
        assert floor.d[a][c] <= floor.d[a][b] + floor.d[b][c]


def test_every_shelf_opens_onto_the_aisle_beside_it(floor):
    for s in floor.shelves.values():
        assert abs(floor.points[floor.at[s.name]][1] - s.y) <= 60


def test_route_visits_everything_once_and_is_never_shorter_than_the_truth(floor):
    rnd = random.Random(3)
    for _ in range(40):
        stops = set(rnd.sample(range(1, len(floor.points)), 7))
        route = walk.shortest(stops, floor.d)
        assert sorted(route) == sorted(stops)
        true = walk.exact(stops, floor.d)
        assert true <= walk.length(route, floor.d) <= true * 1.1


def test_small_and_empty_carts(floor):
    assert walk.shortest([], floor.d) == []
    assert walk.exact([], floor.d) == walk.length([], floor.d) == 0
    assert walk.length(walk.shortest([5], floor.d), floor.d) == 2 * floor.d[0][5] == walk.exact([5], floor.d)


def test_a_start_off_the_aisles_is_refused(cfg):
    with pytest.raises(ValueError, match="on an aisle"):
        Floor([Shelf("A", 100, 90, 1, True)], cfg["floor"], (403, 600))

"""Put orders that sit near each other on the same cart."""

import heapq
from dataclasses import dataclass, field

from .walk import Matrix, length, shortest


@dataclass
class Part:
    """The pairs of one order that travelled on one cart. A part is never split."""

    cart: int
    order: int
    pairs: int = 0
    stops: frozenset[int] = frozenset()
    lines: list[tuple[str, str, int]] = field(default_factory=list)  # item, shelf, pairs


class Costs:
    """Best trip length for a set of stops, remembered."""

    def __init__(self, d: Matrix):
        self.d, self.known = d, {frozenset(): 0}

    def __call__(self, stops: frozenset[int]) -> int:
        if stops not in self.known:
            self.known[stops] = length(shortest(stops, self.d), self.d)
        return self.known[stops]


def union(parts: list[Part]) -> frozenset[int]:
    return frozenset().union(*(p.stops for p in parts))


def regroup(carts: list[list[Part]], d: Matrix, capacity: int) -> list[list[Part]]:
    """Join the two loads that save the most walking, again and again, while they fit on a cart.

    If the result is not shorter than the carts we were given, the given carts are returned.
    """
    cost = Costs(d)
    loads = {i: (p.pairs, p.stops, [p]) for i, p in enumerate(part for cart in carts for part in cart)}
    heap: list[tuple[int, int, int]] = []

    def offer(i: int, j: int) -> None:
        a, b = loads[i], loads[j]
        if a[0] + b[0] <= capacity:
            heapq.heappush(heap, (cost(a[1] | b[1]) - cost(a[1]) - cost(b[1]), i, j))

    ids = list(loads)
    for k, i in enumerate(ids):
        for j in ids[k + 1 :]:
            offer(i, j)
    new = len(ids)
    while heap:
        _, i, j = heapq.heappop(heap)
        if i not in loads or j not in loads:
            continue
        a, b = loads.pop(i), loads.pop(j)
        loads[new] = (a[0] + b[0], a[1] | b[1], a[2] + b[2])
        for k in list(loads):
            if k != new:
                offer(k, new)
        new += 1
    made = [load[2] for load in loads.values()]
    before = sum(cost(union(c)) for c in carts)
    after = sum(cost(union(c)) for c in made)
    return made if after < before else carts

"""How far a cart walks. Point 0 is the start and the finish."""

from itertools import combinations

Matrix = list[list[int]]


def length(order: list[int], d: Matrix) -> int:
    trip = [0, *order, 0]
    return sum(d[a][b] for a, b in zip(trip, trip[1:], strict=False))


def shortest(stops, d: Matrix) -> list[int]:
    """Nearest stop first, then keep improving by reversing and moving pieces of the trip."""
    left = set(stops) - {0}
    trip, here = [0], 0
    while left:
        here = min(left, key=lambda j: (d[here][j], j))
        left.remove(here)
        trip.append(here)
    trip.append(0)
    n = len(trip)
    better = True
    while better:
        better = False
        for i in range(1, n - 1):
            for j in range(i + 1, n - 1):
                if d[trip[i - 1]][trip[j]] + d[trip[i]][trip[j + 1]] < d[trip[i - 1]][trip[i]] + d[trip[j]][trip[j + 1]]:
                    trip[i : j + 1] = trip[i : j + 1][::-1]
                    better = True
        for size in (1, 2, 3):
            for i in range(1, n - size):
                moved = _move(trip, i, size, d)
                if moved:
                    trip, better = moved, True
    return trip[1:-1]


def _move(trip: list[int], i: int, size: int, d: Matrix) -> list[int] | None:
    piece, before, after = trip[i : i + size], trip[i - 1], trip[i + size]
    saved = d[before][piece[0]] + d[piece[-1]][after] - d[before][after]
    if saved <= 0:
        return None
    rest = trip[:i] + trip[i + size :]
    for k in range(len(rest) - 1):
        for p in (piece, piece[::-1]):
            if d[rest[k]][p[0]] + d[p[-1]][rest[k + 1]] - d[rest[k]][rest[k + 1]] < saved:
                return rest[: k + 1] + p + rest[k + 1 :]
    return None


def exact(stops, d: Matrix) -> int:
    """The true shortest length (Held-Karp). Only for small carts, to check `shortest`."""
    s = sorted(set(stops) - {0})
    if len(s) > 13:
        raise ValueError("too many stops for the exact method")
    if not s:
        return 0
    best = {(1 << i, i): d[0][a] for i, a in enumerate(s)}
    for size in range(2, len(s) + 1):
        for group in combinations(range(len(s)), size):
            mask = sum(1 << i for i in group)
            for i in group:
                best[mask, i] = min(best[mask ^ (1 << i), j] + d[s[j]][s[i]] for j in group if j != i)
    full = (1 << len(s)) - 1
    return min(best[full, i] + d[a][0] for i, a in enumerate(s))

"""The usual advice: swap shelf contents so the busiest shelves are nearest the start."""

from collections import Counter

from .floor import Floor


def busiest_first(visits: Counter, floor: Floor, shelves: list[str]) -> dict[str, str]:
    """Where the contents of each shelf go. Every shelf is used once, so the space stays the same."""
    busy = sorted(shelves, key=lambda s: (-visits[s], s))
    near = sorted(shelves, key=lambda s: (floor.d[0][floor.at[s]], s))
    return dict(zip(busy, near, strict=True))

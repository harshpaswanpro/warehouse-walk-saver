"""The walkable floor: shelves open onto aisles, corridors join the aisles."""

import csv
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Shelf:
    name: str
    x: int
    y: int
    level: int
    used: bool


class Floor:
    def __init__(self, shelves: list[Shelf], cfg: dict, start: tuple[int, int] | None = None):
        self.aisles = cfg["aisles_y"]
        self.corridors = cfg["corridors_x"]
        self.right_from = cfg["right_corridor_from_y"]
        self.shelves = {s.name: s for s in shelves}
        sx, sy = start or cfg["start"]
        if sy not in self.aisles:
            raise ValueError(f"the start must be on an aisle, got y={sy}")
        self.points: list[tuple[int, int]] = [(sx, sy)]  # point 0 is where carts start and finish
        index = {self.points[0]: 0}
        self.at: dict[str, int] = {}
        for s in shelves:
            p = (s.x, min(self.aisles, key=lambda a: abs(a - s.y)))
            if p not in index:
                index[p] = len(self.points)
                self.points.append(p)
            self.at[s.name] = index[p]
        self.d = [[self.distance(p, q) for q in self.points] for p in self.points]

    def turn(self, p: tuple[int, int], q: tuple[int, int]) -> int:
        """The corridor to use between two aisles."""
        low = min(p[1], q[1])
        open_ = self.corridors if low >= self.right_from else self.corridors[:-1]
        return min(open_, key=lambda c: abs(p[0] - c) + abs(q[0] - c))

    def distance(self, p: tuple[int, int], q: tuple[int, int]) -> int:
        if p[1] == q[1]:
            return abs(p[0] - q[0])
        c = self.turn(p, q)
        return abs(p[0] - c) + abs(p[1] - q[1]) + abs(q[0] - c)


def load_shelves(path: Path) -> list[Shelf]:
    with path.open(encoding="utf-8", newline="") as f:
        shelves = [Shelf(r["shelf"], int(r["x"]), int(r["y"]), int(r["level"]), r.get("used", "1") == "1") for r in csv.DictReader(f)]
    if len({s.name for s in shelves}) != len(shelves):
        raise ValueError(f"{path.name}: a shelf name appears twice")
    return shelves

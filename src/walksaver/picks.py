"""Read pick lists and check them before anything is planned."""

import csv
import gzip
import io
from dataclasses import dataclass
from pathlib import Path

from .carts import Part
from .floor import Floor

COLUMNS = ["cart", "planned_at", "order", "item", "shelf", "pairs"]


@dataclass(frozen=True)
class Line:
    order: int
    item: str
    shelf: str  # empty when the picking area is not on the map
    pairs: int


@dataclass
class Cart:
    number: int
    planned_at: str
    lines: list[Line]

    @property
    def day(self) -> str:
        return self.planned_at[:10]


def load(path: Path) -> list[Cart]:
    raw = path.read_bytes()
    text = (gzip.decompress(raw) if path.suffix == ".gz" else raw).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        raise ValueError(f"{path.name}: missing columns {', '.join(missing)}")
    carts: dict[int, Cart] = {}
    for n, r in enumerate(reader, 2):
        pairs = int(r["pairs"])
        if pairs < 1:
            raise ValueError(f"{path.name} line {n}: pairs must be 1 or more, got {pairs}")
        cart = carts.setdefault(int(r["cart"]), Cart(int(r["cart"]), r["planned_at"], []))
        cart.lines.append(Line(int(r["order"]), r["item"], r["shelf"], pairs))
    return list(carts.values())


def stops(cart: Cart, floor: Floor, moved: dict[str, str] | None = None) -> list[int]:
    """The places on the pick list, in the order it is written."""
    moved = moved or {}
    return [floor.at[moved.get(x.shelf, x.shelf)] for x in cart.lines if x.shelf]


def parts(cart: Cart, floor: Floor, moved: dict[str, str] | None = None) -> list[Part]:
    moved = moved or {}
    out: dict[int, Part] = {}
    for x in cart.lines:
        part = out.setdefault(x.order, Part(cart.number, x.order))
        shelf = moved.get(x.shelf, x.shelf)
        part.pairs += x.pairs
        part.lines.append((x.item, shelf, x.pairs))
        if shelf:
            part.stops |= {floor.at[shelf]}
    return list(out.values())

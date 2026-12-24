"""Turn the three published files into two small tables."""

import csv
import gzip
import io
from pathlib import Path

import duckdb


def extract(raw: Path, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    c = duckdb.connect()

    def table(name: str, file: str, sep: str, select: str) -> None:
        source = (raw / file).as_posix().replace("'", "''")
        c.execute(f"create table {name} as select row_number() over () r, {select} from read_csv('{source}', delim='{sep}', header=true, all_varchar=true, parallel=false)")

    table("w", "Picking_Wave.csv", ";", 'waveNumber::bigint wave, trim(reference) ref, "Size (US)"::double size, trim(locations) loc')
    # Some order sizes lost their decimal point: 105 means 10.5.
    table(
        "o",
        "Customer_Order.csv",
        ";",
        'waveNumber::bigint wave, orderNumber::bigint ord, trim(Reference) ref, case when "Size (US)"::double > 20 then "Size (US)"::double / 10 else "Size (US)"::double end size,'
        " \"quantity (units)\"::int q, strptime(creationDate, '%d/%m/%Y %H:%M') t",
    )
    table("l", "Storage_Location.csv", ",", "trim(originalLocation) loc, x::int x, y::int y, z::int level")

    want: dict[int, list[list]] = {}
    for wave, ref, size, q, order in c.execute("select wave, ref, size, q, ord from o order by r").fetchall():
        want.setdefault(wave, []).append([(ref, size), q, order])
    times = dict(c.execute("select wave, strftime(max(t), '%Y-%m-%d %H:%M') from o group by wave").fetchall())
    known = {r[0] for r in c.execute("select loc from l").fetchall()}

    rows: list[list] = []
    used, matched, off_map = set(), 0, 0
    for wave, ref, size, loc in c.execute("select wave, ref, size, loc from w order by wave, r").fetchall():
        order = 0  # 0: the picked pair could not be tied to an order line
        for line in want.get(wave, []):
            if line[0] == (ref, size) and line[1] > 0:
                line[1] -= 1
                order = line[2]
                matched += 1
                break
        if loc not in known:
            loc = ""
            off_map += 1
        else:
            used.add(loc)
        key = [wave, order, f"{ref}/{size:g}", loc]
        if rows and rows[-1][:4] == key:
            rows[-1][4] += 1
        else:
            rows.append([*key, 1])

    text = io.StringIO()
    w = csv.writer(text, lineterminator="\n")
    w.writerow(["cart", "planned_at", "order", "item", "shelf", "pairs"])
    w.writerows([[r[0], times[r[0]], *r[1:]] for r in rows])
    with (out / "picks.csv.gz").open("wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0, filename="") as g:
        g.write(text.getvalue().encode())
    with (out / "shelves.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["shelf", "x", "y", "level", "used"])
        w.writerows([[*r, int(r[0] in used)] for r in c.execute("select loc, x, y, level from l order by r").fetchall()])
    pairs = sum(r[4] for r in rows)
    return {"pairs": pairs, "carts": len({r[0] for r in rows}), "tied to an order": matched, "off the map": off_map, "shelves used": len(used)}

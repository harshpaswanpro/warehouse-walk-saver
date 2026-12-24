"""Stop before publishing anything that cannot be right."""


def run(result: dict, cfg: dict) -> list[str]:
    w = result["walk"]
    same = {g["carts_together"]: g for g in result["groups"]}
    main = next(s for s in result["starts"] if s["start"] == cfg["floor"]["start"])
    tests = {
        "sorting a list never makes it longer": all(d["sorted"] <= d["listed"] for d in result["daily"]),
        "grouping never makes a day longer": all(d["grouped"] <= d["sorted"] for d in result["daily"]),
        "days add up to the total": all(sum(d[k] for d in result["daily"]) == w[k] for k in ("listed", "sorted", "grouped")),
        "carts add up": sum(d["carts"] for d in result["daily"]) == result["carts"],
        "savings follow from the totals": abs(1 - w["grouped"] / w["listed"] - result["saving"]["both"]) < 1e-12,
        "the group size table agrees": abs(same[cfg["group"]["carts_together"]]["saving"] - result["saving"]["both"]) < 1e-12,
        "the start point table agrees": abs(main["both"] - result["saving"]["both"]) < 1e-12,
        "the quick route is close to the true shortest": 0 <= result["exact"]["extra"] < 0.01,
        "each range holds its own number": all(
            result["saving"][k + "_range"][0] <= result["saving"][k] <= result["saving"][k + "_range"][1] for k in ("sorted", "both", "busiest")
        ),
    }
    failed = [name for name, ok in tests.items() if not ok]
    if failed:
        raise ValueError("checks failed: " + "; ".join(failed))
    return list(tests)

"""Two still charts for the README."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, SOFT, GRID, RED = "#141414", "#5c5c5c", "#e4e4e4", "#d3132f"


def _clean(ax) -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(length=0, colors=SOFT, labelsize=9)
    ax.set_axisbelow(True)


def _save(fig, path: Path) -> None:
    fig.savefig(path, facecolor="white", metadata={"Software": None})
    plt.close(fig)


def ideas(result: dict, path: Path) -> None:
    w = result["walk"]
    rows = [
        ("Lists as written", w["listed"], INK),
        ("Best-sellers moved to the front,\nbest walking order", w["busiest"], INK),
        ("Best walking order", w["sorted"], INK),
        ("Best walking order and\nnearby orders on one cart", w["grouped"], RED),
    ]
    fig, ax = plt.subplots(figsize=(9, 3.6), dpi=150)
    values = [100 * v / w["listed"] for _, v, _ in rows]
    bars = ax.barh([r[0] for r in rows], values, color=[r[2] for r in rows], height=0.5)
    ax.bar_label(bars, fmt="%.0f", padding=5, color=INK, fontsize=10)
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.set_xlim(0, 110)
    ax.set_title("Walking distance, lists as written = 100", loc="left", color=INK, fontsize=11, fontweight="bold")
    _clean(ax)
    ax.spines["bottom"].set_visible(False)
    fig.text(0.01, 0.01, f"{result['carts']:,} real cart runs, August to October 2023", color=SOFT, fontsize=8)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    _save(fig, path)


def days(result: dict, path: Path) -> None:
    saved = sorted(100 * (1 - d["grouped"] / d["listed"]) for d in result["daily"])
    fig, ax = plt.subplots(figsize=(9, 3.2), dpi=150)
    ax.bar(range(len(saved)), saved, color=INK, width=0.62)
    ax.axhline(100 * result["saving"]["both"], color=RED, linewidth=2)
    ax.annotate(f"all days together {100 * result['saving']['both']:.0f}%", (0, 100 * result["saving"]["both"]), xytext=(0, 5), textcoords="offset points", color=INK, fontsize=9)
    ax.set_xticks([])
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_title("Walking saved on each of the test days, %, smallest to largest", loc="left", color=INK, fontsize=11, fontweight="bold")
    _clean(ax)
    fig.tight_layout()
    _save(fig, path)

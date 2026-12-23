"""Three pictures for the README."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .findings import STAGES  # noqa: E402

INK, SOFT, RED, GREEN, GREY = "#22303c", "#66737f", "#c23b22", "#2c7a4b", "#c9cfd4"


def _axes(title: str, size: tuple[float, float] = (9, 4.2)):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": INK})
    fig, ax = plt.subplots(figsize=size, dpi=130, layout="constrained")
    ax.set_title(title, loc="left", fontweight="bold", fontsize=14, pad=12)
    ax.spines[["top", "right"]].set_visible(False)
    return fig, ax


def draw(f: dict, folder: Path) -> None:
    folder.mkdir(exist_ok=True)
    split = f["time_split"]
    fig, ax = _axes("A paid loan mostly waits for the customer")
    colors = [GREY, RED, INK, RED]
    ax.barh(STAGES[::-1], [split[s] for s in STAGES[::-1]], color=colors[::-1], height=0.55)
    for i, s in enumerate(STAGES[::-1]):
        ax.text(split[s] + 0.12, i, f"{split[s]:.1f} days", va="center")
    ax.set_xlabel("average days per paid loan (red: waiting for the customer)")
    ax.tick_params(axis="y", length=0)
    fig.savefig(folder / "time.png")
    plt.close(fig)

    paid = f["send_backs"]["paid"]
    fig, ax = _axes("Every trip back for papers adds days")
    names = ["right first time", "sent back once", "twice", "3 times", "4 or more"][: len(paid)]
    ax.bar(names, [r["median_days"] for r in paid], color=[GREEN] + [RED] * (len(paid) - 1), width=0.6)
    for i, r in enumerate(paid):
        ax.text(i, r["median_days"] + 0.5, f"{r['median_days']:.0f} days\n{r['loans']:,} loans", ha="center")
    ax.set_ylim(0, max(r["median_days"] for r in paid) * 1.25)
    ax.set_ylabel("days to payment, middle case")
    fig.savefig(folder / "send_backs.png")
    plt.close(fig)

    early, day = f["reminder"]["early"], f["reminder"]["day"]
    fig, ax = _axes(f"By day {day}, silence usually ends in a cancelled application")
    x, y = [r["day"] for r in early], [100 * r["cancelled"] / r["silent"] for r in early]
    ax.plot(x, y, color=INK, lw=2)
    ax.plot([day], [y[x.index(day)]], "o", color=RED, ms=10)
    ax.annotate(f"day {day}: {y[x.index(day)]:.0f}%", (day, y[x.index(day)]), xytext=(10, -18), textcoords="offset points", color=RED, fontweight="bold")
    ax.set_xticks(x)
    ax.set_ylim(0, 100)
    ax.set_ylabel("% of silent customers who end cancelled")
    ax.set_xlabel("days since the offer, applications from January to June 2016")
    fig.savefig(folder / "silence.png")
    plt.close(fig)

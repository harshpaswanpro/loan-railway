"""Write docs/index.html: one self-contained page with a model railway that replays real applications."""

import json
from dataclasses import asdict
from pathlib import Path

import duckdb
import numpy as np

from .findings import STAGES, rows
from .policy import BUGS, PACK, Loan

ENDS = {"paid": "P", "denied": "X", "cancelled": "S"}


def trains(c: duckdb.DuckDBPyConnection, weeks: list[str], count: int, seed: int) -> list[dict]:
    """A random draw of applications from two weeks, with no ids. Times are hours, amounts are rounded to 500 euros."""
    pool = rows(c, """select j.app, j.outcome, a.goal, a.asked, epoch(j.started - ?::timestamp) / 3600 as start from journeys j join apps a using (app)
                      where j.started >= ?::timestamp and j.started < ?::timestamp and j.outcome <> 'open' order by j.app""", [weeks[0], *weeks])
    if len(pool) < count:
        raise ValueError(f"only {len(pool)} applications in those weeks")
    out = []
    for i in np.random.default_rng(seed).choice(len(pool), count, replace=False):
        a = pool[int(i)]
        legs: list[list] = []
        for leg in rows(c, "select stage, days * 24 as hours from legs where app = ? order by moment, nr", [a["app"]]):
            k = STAGES.index(leg["stage"])
            if legs and legs[-1][0] == k:
                legs[-1][1] += leg["hours"]
            else:
                legs.append([k, leg["hours"]])
        out.append({"s": round(a["start"], 1), "g": a["goal"], "e": int(round(a["asked"] / 500) * 500), "o": ENDS[a["outcome"]],
                    "l": [[k, round(h, 1)] for k, h in legs]})
    return sorted(out, key=lambda t: t["s"])


def page_data(c: duckdb.DuckDBPyConnection, cfg: dict, found: dict, backlog: list[dict]) -> dict:
    return {
        **{k: found[k] for k in ("outcomes", "time_split", "send_backs", "what_if", "reminder", "timer", "acceptance", "pack")},
        "stages": STAGES, "trains": trains(c, cfg["train_weeks"], cfg["trains"], cfg["seed"]), "stories": backlog, "policy": cfg["policy"], "bugs": BUGS,
        "cases": [{"code": t.code, "title": t.title, "loan": asdict(t.loan), "expect": t.expect} for t in PACK],
    }


def random_loans(count: int, seed: int) -> list[Loan]:
    """Loans near the limits, used to prove the page and the Python code decide alike."""
    r = np.random.default_rng(seed)
    return [Loan(int(r.integers(8, 32)) * 500, int(r.integers(0, 26)) * 500, int(r.integers(0, 12)) * 500, int(r.integers(0, 12)) * 500, int(r.integers(2, 20)) * 500,
                 bool(r.random() < 0.15), bool(r.random() > 0.15), int(r.integers(0, 4))) for _ in range(count)]


def write_page(out: Path, data: dict) -> None:
    template = Path(__file__).with_name("site.html").read_text(encoding="utf-8")
    if template.count("/*DATA*/null") != 1:
        raise ValueError("the page template has no single data slot")
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(template.replace("/*DATA*/null", text), encoding="utf-8", newline="\n")

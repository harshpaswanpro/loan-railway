"""Fetch the public loan log, check it, and turn it into tables."""

import gzip
import hashlib
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import duckdb
import pandas as pd

EVENT = {
    "concept:name": "step", "lifecycle:transition": "phase", "time:timestamp": "moment", "org:resource": "person", "OfferID": "offer",
    "EventID": "event", "OfferedAmount": "amount", "NumberOfTerms": "terms", "MonthlyCost": "instalment",
}
CASE = {"concept:name": "app", "LoanGoal": "goal", "ApplicationType": "kind", "RequestedAmount": "asked"}
NUMBERS = ("amount", "terms", "instalment")


def fetch(url: str, md5: str, path: Path) -> None:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=60) as r, part.open("wb") as f:
            while block := r.read(1 << 20):
                f.write(block)
        part.replace(path)
    if hashlib.md5(path.read_bytes(), usedforsecurity=False).hexdigest() != md5:
        raise ValueError(f"{path} is not the expected file: delete it and run fetch again")


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def read(path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read one application at a time, so the 1.2 million steps never sit in memory as XML."""
    events: list[dict] = []
    apps: list[dict] = []
    with gzip.open(path, "rb") as f:
        walk = ET.iterparse(f, events=("start", "end"))
        _, root = next(walk)
        for when, node in walk:
            if when != "end" or _local(node.tag) != "trace":
                continue
            app = {CASE[c.get("key")]: c.get("value") for c in node if c.get("key") in CASE}
            apps.append(app)
            for child in node:
                if _local(child.tag) == "event":
                    events.append({"app": app["app"], **{EVENT[a.get("key")]: a.get("value") for a in child if a.get("key") in EVENT}})
            root.clear()
    if not events:
        raise ValueError(f"{path} holds no applications")
    e, a = pd.DataFrame(events), pd.DataFrame(apps)
    for name in EVENT.values():
        if name not in e:
            e[name] = None
    e["moment"] = pd.to_datetime(e["moment"], utc=True, format="ISO8601").dt.tz_localize(None)
    for name in NUMBERS:
        e[name] = pd.to_numeric(e[name])
    a["asked"] = pd.to_numeric(a["asked"])
    return e, a


def connect(events: pd.DataFrame, apps: pd.DataFrame) -> duckdb.DuckDBPyConnection:
    c = duckdb.connect()
    c.register("raw_events", events)
    c.register("raw_apps", apps)
    c.execute(Path(__file__).with_name("tables.sql").read_text(encoding="utf-8"))
    return c

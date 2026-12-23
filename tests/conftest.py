import gzip
from datetime import datetime, timedelta

import pytest

from loanline import source

START = datetime(2016, 1, 4, 9)
SENT = [("A_Create Application", 0), ("A_Accepted", 1), ("O_Create Offer", 1), ("O_Sent (mail and online)", 1), ("A_Complete", 1)]


def steps(kind: str) -> list[tuple[str, float]]:
    """A few hand-made journeys, in days, whose answers can be checked on paper."""
    return {
        "clean": [*SENT, ("O_Returned", 6), ("A_Validating", 6), ("O_Accepted", 8), ("A_Pending", 8)],
        "loop": [*SENT, ("O_Returned", 6), ("A_Validating", 6), ("A_Incomplete", 7), ("A_Validating", 12), ("O_Accepted", 13), ("A_Pending", 13)],
        "skipped": [*SENT, ("O_Returned", 6), ("A_Validating", 6), ("A_Incomplete", 7), ("O_Accepted", 10), ("A_Pending", 10)],
        "silent": [*SENT, ("A_Cancelled", 32), ("O_Cancelled", 32)],
        "denied": [*SENT, ("O_Returned", 6), ("A_Validating", 6), ("A_Denied", 9), ("O_Refused", 9)],
        "same person": [*SENT, ("O_Returned", 6), ("A_Validating", 6), ("O_Accepted", 8), ("A_Pending", 8)],
    }[kind]


def write_log(path, journeys: list[tuple[str, datetime]]) -> None:
    def s(k, v):
        return f'<string key="{k}" value="{v}"/>'

    out = ['<?xml version="1.0"?><log xmlns="http://www.xes-standard.org/">']
    for n, (kind, start) in enumerate(journeys):
        out.append(f'<trace>{s("concept:name", f"App_{n}")}{s("LoanGoal", "Car")}{s("ApplicationType", "New credit")}<float key="RequestedAmount" value="{5000 + n}"/>')
        for i, (name, day) in enumerate(steps(kind)):
            offer, person = f"Offer_{n}", "maker" if name == "O_Create Offer" or (name == "A_Pending" and kind == "same person") else "checker"
            out.append(f'<event>{s("concept:name", name)}{s("lifecycle:transition", "complete")}{s("org:resource", person)}'
                       f'<date key="time:timestamp" value="{(start + timedelta(days=day, seconds=i / 100)).isoformat()}+00:00"/>')
            if name == "O_Create Offer":
                out.append(f'{s("EventID", offer)}<float key="OfferedAmount" value="5000"/><int key="NumberOfTerms" value="50"/><float key="MonthlyCost" value="110"/>')
            else:
                out.append(s("EventID", f"e{n}_{i}") + (s("OfferID", offer) if name.startswith("O_") else ""))
            out.append("</event>")
        out.append("</trace>")
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write("".join(out) + "</log>")


@pytest.fixture
def make(tmp_path):
    def build(*kinds, start=START):
        path = tmp_path / "log.xes.gz"
        write_log(path, [k if isinstance(k, tuple) else (k, start) for k in kinds])
        return source.connect(*source.read(path))
    return build

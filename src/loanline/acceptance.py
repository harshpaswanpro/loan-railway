"""Business rules written as acceptance tests, then run against every real application."""

from dataclasses import dataclass

import duckdb

from .findings import rows


@dataclass(frozen=True)
class Rule:
    code: str
    text: str
    tested: str  # SQL that counts the cases the rule applies to
    broken: str  # SQL that counts the cases that break it


NO_RECHECK = """from (select s.app, s.step, lead(s.step) over (partition by s.app order by s.moment, s.nr) as next_step
                      from steps s where s.step like 'A!_%' escape '!') where step = 'A_Incomplete' and next_step = 'A_Pending'"""
APPROVED = "from offers o join steps p on p.app = o.app and p.step = 'A_Pending' where o.accepted"
SAME_MOMENT = "from offers o join steps a on a.offer = o.offer and a.step = 'O_Accepted' join journeys j on j.app = o.app"

RULES = [
    Rule("AT-01", "An application ends once: paid, denied or cancelled.",
         "from journeys where outcome <> 'open'", "from journeys where endings > 1"),
    Rule("AT-02", "A paid loan has exactly one accepted offer.",
         "from journeys where outcome = 'paid'",
         "from journeys j where outcome = 'paid' and (select count(*) from offers o where o.app = j.app and o.accepted) <> 1"),
    Rule("AT-03", "An offer is accepted only after it was sent and came back signed.",
         "from offers where accepted", "from offers where accepted and not (sent and returned)"),
    Rule("AT-04", "Payment is released within one minute of the accepted offer.",
         SAME_MOMENT, SAME_MOMENT + " where j.ended is null or abs(epoch(j.ended - a.moment)) > 60"),
    Rule("AT-05", "When an application ends, no offer stays open.",
         "from offers join journeys using (app) where outcome <> 'open'",
         "from offers join journeys using (app) where outcome <> 'open' and not accepted and not closed"),
    Rule("AT-06", "The instalments of an offer add up to at least the amount lent.",
         "from offers", "from offers where instalment * terms < amount"),
    Rule("AT-07", "Papers marked missing are checked again before payment.",
         "from journeys where outcome = 'paid' and sent_back > 0", NO_RECHECK),
    Rule("AT-08", "The person who made the offer does not approve the payment.",
         APPROVED, APPROVED + " and o.maker = p.person"),
]


def run(c: duckdb.DuckDBPyConnection) -> list[dict]:
    out = []
    for r in RULES:
        n, bad = (rows(c, "select count(*) as n " + q)[0]["n"] for q in (r.tested, r.broken))
        out.append({"code": r.code, "rule": r.text, "tested": n, "broken": bad, "passed": bad == 0})
    return out

"""Where the time goes, what sending papers back costs, and when silence means no."""

import duckdb
import numpy as np

STAGES = ["application and offer", "waiting for customer", "checking papers", "papers missing"]


def rows(c: duckdb.DuckDBPyConnection, sql: str, args: list | None = None) -> list[dict]:
    r = c.execute(sql, args or [])
    names = [d[0] for d in r.description]
    return [dict(zip(names, x, strict=True)) for x in r.fetchall()]


def outcomes(c: duckdb.DuckDBPyConnection) -> list[dict]:
    return rows(c, """select outcome, count(*) as apps, median(epoch(ended - started)) / 86400 as median_days
                      from journeys group by outcome order by apps desc""")


def time_split(c: duckdb.DuckDBPyConnection) -> dict:
    """Average days a paid loan spends in each stage. The stages add up to the whole journey."""
    got = {r["stage"]: r["days"] for r in rows(c, """
        with paid as (select app from journeys where outcome = 'paid')
        select stage, sum(days) / (select count(*) from paid) as days from legs join paid using (app) group by stage""")}
    return {s: got.get(s, 0.0) for s in STAGES}


def send_backs(c: duckdb.DuckDBPyConnection) -> dict:
    first = rows(c, "select count(*) as checked, count(*) filter (sent_back > 0) as sent_back from journeys where checked is not null")[0]
    paid = rows(c, """select least(sent_back, 4) as times, count(*) as loans, median(epoch(ended - started)) / 86400 as median_days
                      from journeys where outcome = 'paid' group by times order by times""")
    return {**first, "paid": paid}


def what_if(c: duckdb.DuckDBPyConnection, seed: int) -> list[dict]:
    """Median days to payout if a share of the sent-back loans had arrived with the right papers.

    Two answers, because nobody can see that world. 'careful' removes only the days spent waiting for papers.
    'hopeful' also gives the loan the checking time of a random loan that was right first time.
    """
    d = c.execute("""
        select j.app, j.sent_back, epoch(j.ended - j.started) / 86400 as total, epoch(j.ended - j.checked) / 86400 as after_check,
               coalesce(sum(l.days) filter (l.stage = 'papers missing'), 0) as missing
        from journeys j join legs l using (app) where j.outcome = 'paid' and j.checked is not null group by all order by j.app""").fetchnumpy()
    back, total, after, missing = d["sent_back"] > 0, d["total"], d["after_check"], d["missing"]
    if back.all() or not back.any():
        raise ValueError("need loans that were sent back and loans that were not")
    rng = np.random.default_rng(seed)
    turn = rng.random(len(total))
    careful = total - missing
    hopeful = np.where(back, total - after + rng.choice(after[~back], len(total)), total)
    out = []
    for share in range(0, 101, 10):
        fixed = back & (turn < share / 100)
        out.append({"share": share, "loans": int(fixed.sum()), "careful": float(np.median(np.where(fixed, careful, total))),
                    "hopeful": float(np.median(np.where(fixed, hopeful, total)))})
    return out


def silence(c: duckdb.DuckDBPyConnection, days: list[int], before: str | None = None, since: str | None = None) -> list[dict]:
    """For each day after the offer: how many customers are still silent, and how many of those are cancelled in the end."""
    return rows(c, """
        with waits as (
          select outcome, returned is null as never, epoch(coalesce(returned, ended) - sent) / 86400 as days, returned is not null as replied
          from journeys where sent is not null and ended is not null and started < coalesce(?::timestamp, 'infinity') and started >= coalesce(?::timestamp, '-infinity')
        )
        select d.day, count(*) filter (days >= d.day) as silent,
               count(*) filter (days >= d.day and never and outcome = 'cancelled') as cancelled,
               count(*) filter (replied and days < d.day) / nullif(count(*) filter (replied), 0) as replied_by
        from waits, (select unnest(?::int[]) as day) d group by d.day order by d.day""", [before, since, days])


def reminder(c: duckdb.DuckDBPyConnection, days: list[int], share: float, split: str) -> dict:
    early = silence(c, days, before=split)
    good = [r["day"] for r in early if r["silent"] and r["cancelled"] / r["silent"] >= share]
    if not good:
        raise ValueError("no reminder day reaches the share in config.yml")
    late = silence(c, [good[0]], since=split)[0]
    lost = rows(c, """select count(*) as n from journeys
                      where outcome = 'cancelled' and returned is null and sent is not null and started >= ?::timestamp""", [split])[0]["n"]
    return {"day": good[0], "early": early, "late": late, "late_cancelled": lost}


def timer(c: duckdb.DuckDBPyConnection) -> dict:
    """Silent applications that were closed 30 to 32 days after the offer: the mark of an automatic timer."""
    return rows(c, """select count(*) as silent, count(*) filter (epoch(ended - sent) / 86400 between 30 and 32) as by_timer
                      from journeys where outcome = 'cancelled' and returned is null and sent is not null""")[0]

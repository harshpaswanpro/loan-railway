from datetime import datetime

import pytest

from loanline import findings

LATE = datetime(2016, 9, 1, 9)


def test_outcomes(make):
    got = {r["outcome"]: r["apps"] for r in findings.outcomes(make("clean", "loop", "silent", "denied"))}
    assert got == {"paid": 2, "cancelled": 1, "denied": 1}


def test_stage_days_add_up_to_the_journey(make):
    got = findings.time_split(make("loop"))
    assert got == pytest.approx({"application and offer": 1, "waiting for customer": 5, "checking papers": 2, "papers missing": 5}, abs=0.001)
    assert sum(got.values()) == pytest.approx(13, abs=0.001)


def test_denied_loans_are_not_in_the_time_split(make):
    assert sum(findings.time_split(make("clean", "denied", "silent")).values()) == pytest.approx(8, abs=0.001)


def test_send_backs(make):
    got = findings.send_backs(make("clean", "loop", "skipped", "silent"))
    assert (got["checked"], got["sent_back"]) == (3, 2)
    assert [(r["times"], r["loans"]) for r in got["paid"]] == [(0, 1), (1, 2)]


def test_what_if_starts_at_today_and_removes_only_waiting(make):
    got = findings.what_if(make("clean", "loop", "loop", "loop"), seed=1)
    assert got[0]["careful"] == got[0]["hopeful"] == pytest.approx(13, abs=0.001)
    assert got[-1]["loans"] == 3
    assert got[-1]["careful"] == pytest.approx(8, abs=0.001)   # 13 days less 5 spent waiting for papers
    assert got[-1]["hopeful"] == pytest.approx(8, abs=0.001)   # 6 days to the first check, then 2 like the clean loan


def test_what_if_needs_both_kinds(make):
    with pytest.raises(ValueError, match="sent back"):
        findings.what_if(make("clean", "clean"), seed=1)


def test_silence_counts_only_those_still_waiting(make):
    got = findings.silence(make("clean", "loop", "silent"), [3, 14])
    assert [(r["silent"], r["cancelled"]) for r in got] == [(3, 1), (1, 1)]
    assert got[1]["replied_by"] == 1


def test_reminder_day_ignores_later_months(make):
    early = [("clean", datetime(2016, 2, 1, 9)), ("silent", datetime(2016, 2, 1, 9))]
    one = findings.reminder(make(*early, ("silent", LATE)), [3, 14], 0.66, "2016-07-01")
    two = findings.reminder(make(*early, *[("clean", LATE)] * 5, ("silent", LATE)), [3, 14], 0.66, "2016-07-01")
    assert one["day"] == two["day"] == 14 and one["early"] == two["early"]
    assert two["late"]["silent"] == 1 and two["late_cancelled"] == 1


def test_reminder_says_so_when_no_day_is_good_enough(make):
    with pytest.raises(ValueError, match="no reminder day"):
        findings.reminder(make("clean", "loop"), [3], 0.9, "2016-07-01")


def test_timer(make):
    assert findings.timer(make("silent", "clean")) == {"silent": 1, "by_timer": 1}

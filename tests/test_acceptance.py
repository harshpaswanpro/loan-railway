import pytest

from loanline import acceptance


def broken(c) -> dict:
    return {r["code"]: r["broken"] for r in acceptance.run(c) if not r["passed"]}


def test_good_journeys_break_nothing(make):
    assert broken(make("clean", "loop", "silent", "denied")) == {}


def test_payment_without_a_new_check(make):
    assert broken(make("clean", "skipped", "loop")) == {"AT-07": 1}


def test_one_person_makes_and_approves(make):
    assert broken(make("clean", "same person")) == {"AT-08": 1}


@pytest.mark.parametrize(("code", "change"), [
    ("AT-01", "update journeys set endings = 2 where app = 'App_0'"),
    ("AT-02", "insert into offers select 'extra', app, maker, amount, terms, instalment, true, true, true, false from offers where app = 'App_0'"),
    ("AT-03", "update offers set returned = false where app = 'App_0'"),
    ("AT-04", "update journeys set ended = ended + interval 2 minute where app = 'App_0'"),
    ("AT-05", "update offers set closed = false where app = 'App_1'"),
    ("AT-06", "update offers set instalment = 90 where app = 'App_0'"),
])
def test_each_rule_notices_its_own_fault(make, code, change):
    c = make("clean", "silent")
    assert broken(c) == {}
    c.execute(change)
    assert broken(c)[code] == 1

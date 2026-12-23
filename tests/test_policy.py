from dataclasses import replace

import pytest

from loanline.policy import BUGS, FIRST_DRAFT, GO, OTHER, PACK, STOP, Loan, Policy, caught, decide
from loanline.site import random_loans

P = Policy(income_limit=300_000, repayment_cap=0.5, cooling_off_days=1)
FAIR = Loan(12000, 8000, 2000, 0, 3000)


@pytest.mark.parametrize("case", PACK, ids=lambda c: c.code)
def test_pack_agrees_with_the_rules(case):
    assert decide(case.loan, P) == case.expect


@pytest.mark.parametrize("bug", BUGS)
def test_pack_finds_every_bug(bug):
    assert caught(PACK, P)[bug]


def test_a_hurried_pack_misses_most():
    assert sum(map(bool, caught(PACK[:FIRST_DRAFT], P).values())) < len(BUGS) / 2


@pytest.mark.parametrize("bug", BUGS)
def test_each_bug_changes_some_answer(bug):
    assert any(decide(a, P, bug) != decide(a, P) for a in random_loans(4000, 1))


def test_limits_are_inclusive():
    assert decide(Loan(15000, 10000, 0, 0, 12500), P) == GO       # exactly on both limits
    assert decide(Loan(15000, 10000, 0, 0, 12501), P) == STOP
    assert decide(Loan(15000, 10001, 0, 0, 100), P) == OTHER


def test_policy_comes_from_settings():
    assert decide(FAIR, replace(P, repayment_cap=0.2)) == STOP
    assert decide(FAIR, replace(P, income_limit=200_000)) == OTHER

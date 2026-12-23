"""The microfinance eligibility rules, ten wrong versions of them, and a test pack that must catch every one."""

from collections.abc import Callable
from dataclasses import dataclass

GO, OTHER, STOP = "go", "other product", "stop"


@dataclass(frozen=True)
class Loan:
    earner_1: int          # monthly income of the first earner, rupees
    earner_2: int          # monthly income of the second earner
    old_micro: int         # monthly repayments on microfinance loans the household already has
    old_secured: int       # monthly repayments on its other loans, such as gold or vehicle
    new_emi: int           # monthly repayment of the loan asked for
    collateral: bool = False
    facts_given: bool = True   # the Key Facts Statement was given before signing
    cooling_off: int = 3       # days in which the borrower may leave without penalty


@dataclass(frozen=True)
class Policy:
    income_limit: int
    repayment_cap: float
    cooling_off_days: int


def decide(a: Loan, p: Policy, bug: str = "") -> str:
    """The right answer when bug is empty. Each bug changes one thing, the way a real build goes wrong."""
    income = a.earner_1 + (0 if bug == "one earner" else a.earner_2)
    yearly, limit = income * 12, p.income_limit + (50_000 if bug == "limit typo" else 0)
    if yearly >= limit if bug == "limit edge" else yearly > limit:
        return OTHER
    if a.collateral and bug != "collateral":
        return OTHER
    owed = a.new_emi
    if bug != "old loans":
        owed += a.old_micro + (0 if bug == "secured loans" else a.old_secured)
    most = income * (p.repayment_cap + (0.05 if bug == "cap typo" else 0))
    if owed >= most if bug == "cap edge" else owed > most:
        return STOP
    if not a.facts_given and bug != "facts":
        return STOP
    if a.cooling_off < p.cooling_off_days and bug != "cooling off":
        return STOP
    return GO


BUGS = {
    "one earner": "Counts only the first earner's income",
    "limit typo": "Income limit typed as 3,50,000",
    "limit edge": "Turns away a household at exactly 3,00,000",
    "collateral": "Ignores that the loan has collateral",
    "old loans": "Forgets the loans the household already has",
    "secured loans": "Counts old microfinance loans but not gold or vehicle loans",
    "cap typo": "Repayment cap typed as 55%",
    "cap edge": "Refuses a household at exactly 50%",
    "facts": "Pays out without the Key Facts Statement",
    "cooling off": "Allows a loan with no cooling-off period",
}


@dataclass(frozen=True)
class Case:
    code: str
    rule: str
    title: str
    loan: Loan
    expect: str


PACK = [
    Case("UAT-01", "all", "Ordinary household, everything in order", Loan(12000, 8000, 2000, 0, 3000), GO),
    Case("UAT-02", "income", "Household earns well above the limit", Loan(30000, 10000, 0, 0, 5000), OTHER),
    Case("UAT-03", "repayment", "Repayments far above half the income", Loan(10000, 5000, 5000, 0, 6000), STOP),
    Case("UAT-04", "income", "Household at exactly 3,00,000 a year", Loan(15000, 10000, 0, 0, 5000), GO),
    Case("UAT-05", "income", "Household just above 3,00,000 a year", Loan(15000, 10500, 0, 0, 5000), OTHER),
    Case("UAT-06", "repayment", "Repayments at exactly half the income", Loan(12000, 8000, 4000, 0, 6000), GO),
    Case("UAT-07", "repayment", "Repayments just above half the income", Loan(12000, 8000, 4000, 0, 6100), STOP),
    Case("UAT-08", "repayment", "A gold loan pushes the household over half", Loan(12000, 8000, 2000, 5000, 4000), STOP),
    Case("UAT-09", "repayment", "Affordable only with the second earner", Loan(9000, 9000, 2000, 0, 5000), GO),
    Case("UAT-10", "collateral", "Loan secured on property", Loan(12000, 8000, 0, 0, 5000, collateral=True), OTHER),
    Case("UAT-11", "facts", "Key Facts Statement not given", Loan(12000, 8000, 0, 0, 5000, facts_given=False), STOP),
    Case("UAT-12", "cooling off", "No cooling-off period", Loan(12000, 8000, 0, 0, 5000, cooling_off=0), STOP),
]
FIRST_DRAFT = 3  # the first three cases: one for each signal, the way a hurried test plan starts


def caught(pack: list[Case], p: Policy, build: Callable[[Loan, Policy, str], str] = decide) -> dict[str, list[str]]:
    """For each wrong version, the test cases that notice it."""
    return {bug: [t.code for t in pack if build(t.loan, p, bug) != t.expect] for bug in BUGS}

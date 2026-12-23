"""Write the requirements document, the backlog, the test pack and the table that ties them together.

Every number comes from the results, so the papers cannot drift away from the data.
"""

import csv
from dataclasses import asdict
from pathlib import Path

from .policy import PACK


def stories(f: dict) -> list[dict]:
    back, rem, split = f["send_backs"], f["reminder"], f["time_split"]
    at = {r["code"]: r for r in f["acceptance"]}
    share = back["sent_back"] / back["checked"]
    late = rem["late"]
    return [
        {"code": "US-01", "priority": "Must", "title": "Papers checklist before the first check",
         "story": "As a borrower, I want to see exactly which papers my loan needs before I send them, so that my application is not sent back.",
         "why": f"{share:.0%} of checked applications were sent back for missing papers.",
         "accept": "Given a loan type, when the borrower opens the upload page, then every required paper is listed. "
                   "Given a required paper is missing, when they press Send, then the missing paper is named and nothing is sent.",
         "tests": ""},
        {"code": "US-02", "priority": "Must", "title": f"Reminder on day {rem['day']} of silence",
         "story": "As a loan officer, I want a call list of customers who have not answered their offer, so that I reach them before the timer closes it.",
         "why": f"In the later months, {late['cancelled'] / late['silent']:.0%} of customers still silent on day {rem['day']} ended up cancelled.",
         "accept": f"Given an offer was sent {rem['day']} days ago and no papers came back, when the daily job runs, then the customer is on the call list. "
                   "Given papers have arrived, then the customer is not on the list.",
         "tests": ""},
        {"code": "US-03", "priority": "Must", "title": "No payment while papers are marked missing",
         "story": "As a credit manager, I want payment blocked until missing papers are checked again, so that no loan is paid on an incomplete file.",
         "why": f"{at['AT-07']['broken']:,} of {at['AT-07']['tested']:,} loans that were sent back were paid with no new check recorded.",
         "accept": "Given the status is Papers missing, when someone releases payment, then it is refused with the reason. "
                   "Given a new check is recorded, then payment is allowed.",
         "tests": "AT-07"},
        {"code": "US-04", "priority": "Must", "title": "Two people for every payment",
         "story": "As an auditor, I want the maker of an offer kept from approving its payment, so that one person cannot pay out alone.",
         "why": f"{at['AT-08']['broken']} of {at['AT-08']['tested']:,} payments were approved by the person who made the offer.",
         "accept": "Given I made the offer, when I open the payment screen, then Approve is off and says why.",
         "tests": "AT-08"},
        {"code": "US-05", "priority": "Must", "title": "Eligibility limits kept in settings",
         "story": "As a policy owner, I want the income limit and repayment cap in settings with a version, so that a rule change needs no code change.",
         "why": "RBI sets the household income limit and the 50% repayment cap, and can change them.",
         "accept": "Given a household exactly on a limit, then the loan passes that rule. Given it is one step over, then it does not. "
                   "Given old loans of any kind, then their repayments are counted.",
         "tests": "UAT-01 UAT-02 UAT-03 UAT-04 UAT-05 UAT-06 UAT-07 UAT-08 UAT-09 UAT-10"},
        {"code": "US-06", "priority": "Must", "title": "Key facts and a way out",
         "story": "As a borrower, I want the key facts before I sign and at least a day to change my mind, so that I am not trapped in a loan.",
         "why": "RBI's Digital Lending Directions ask for a Key Facts Statement and a cooling-off period of at least one day.",
         "accept": "Given no Key Facts Statement was given, then payment is refused. Given a cooling-off period under one day, then the product cannot be saved.",
         "tests": "UAT-11 UAT-12"},
        {"code": "US-07", "priority": "Should", "title": "Who is holding this loan?",
         "story": "As a branch manager, I want each open loan to show who must act next and for how long, so that I chase the right person.",
         "why": f"A paid loan spent {split['waiting for customer'] + split['papers missing']:.1f} of {sum(split.values()):.1f} days waiting for the customer.",
         "accept": "Given any open loan, then the screen shows the stage, who must act and the days so far. The stage days add up to the age of the loan.",
         "tests": ""},
        {"code": "US-08", "priority": "Should", "title": "One ending only",
         "story": "As a report owner, I want an application to end once, so that totals are never counted twice.",
         "why": f"{at['AT-01']['broken']} application recorded its ending twice.",
         "accept": "Given an application has ended, when another ending arrives, then it is refused and logged.",
         "tests": "AT-01"},
    ]


def brd(f: dict, backlog: list[dict]) -> str:
    out, split, rem = {r["outcome"]: r for r in f["outcomes"]}, f["time_split"], f["reminder"]
    total = sum(r["apps"] for r in f["outcomes"])
    half = next(r for r in f["what_if"] if r["share"] == 50)
    now, back = f["what_if"][0]["careful"], f["send_backs"]
    lines = [
        "# Business requirements: a loan line with fewer stops", "",
        "Written by `loanline run` from the results. A practice document for a made-up lender. It is not the work of, or approved by, any real company.", "",
        "## 1. The problem", "",
        f"Of {total:,} applications, {out['paid']['apps']:,} were paid and {out['cancelled']['apps']:,} were cancelled. "
        f"A paid loan took {now:.1f} days in the middle case. On average it spent {split['waiting for customer']:.1f} days waiting for the customer's first reply, "
        f"{split['papers missing']:.1f} days waiting for missing papers and {split['checking papers']:.1f} days being checked.", "",
        "## 2. Goals", "",
        "| Goal | Today | Target | How it is measured |", "|---|---|---|---|",
        f"| Fewer files sent back | {back['sent_back'] / back['checked']:.0%} of checked files | Half of today's | Files with a Papers missing status |",
        f"| Faster payout | {now:.1f} days | {half['hopeful']:.1f} to {half['careful']:.1f} days, if half the send-backs go away | Middle case, application to payment |",
        f"| Fewer silent endings | {rem['late_cancelled']:,} in the later months | To be set after a trial | Cancelled with no papers returned |", "",
        "The payout target is an estimate. The reminder has no target, because old data cannot show what a reminder would have changed.", "",
        "## 3. In scope", "", "Application, offer, papers, checks, payment and the rules between them.", "",
        "## 4. Out of scope", "", "Credit scoring, collections, accounting, and connections to identity or payment services.", "",
        "## 5. Process", "", "```mermaid", "flowchart LR", "  A[Application and offer] --> B[Waiting for customer]", "  B --> C[Checking papers]",
        "  C -->|something missing| D[Papers missing]", "  D --> C", "  C --> P((Paid))", "  C --> X((Denied))", "  B -->|silent for 31 days| S((Cancelled))",
        "  D -.->|seen in the data, blocked by US-03| P", "```", "", "## 6. Requirements", ""]
    for s in backlog:
        lines += [f"### {s['code']} {s['title']} ({s['priority']})", "", s["story"], "", f"**Why:** {s['why']}", "", f"**Accepted when:** {s['accept']}", "",
                  f"**Tests:** {s['tests'].replace(' ', ', ') or 'to be written when the screen is designed'}", ""]
    lines += ["## 7. Questions for the lender", "",
              "1. Is a new check really skipped before those payments, or is it done and not recorded?",
              "2. May one person make and approve a small loan?",
              "3. Which papers are asked for most often, by loan type? The log does not say.",
              "4. Who may change the limits in settings, and who approves the change?", ""]
    return "\n".join(lines)


def _table(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def trace(backlog: list[dict]) -> list[dict]:
    """One line for each requirement and test. A test no requirement asks for is an error."""
    lines = [{"requirement": s["code"], "title": s["title"], "test": t} for s in backlog for t in (s["tests"].split() or ["not written yet"])]
    lost = {c.code for c in PACK} - {r["test"] for r in lines}
    if lost:
        raise ValueError(f"tests without a requirement: {sorted(lost)}")
    return lines


def write(folder: Path, f: dict) -> list[dict]:
    folder.mkdir(exist_ok=True)
    backlog = stories(f)
    (folder / "BRD.md").write_text(brd(f, backlog), encoding="utf-8", newline="\n")
    _table(folder / "user_stories.csv", [{"Summary": f"{s['code']} {s['title']}", "Issue Type": "Story", "Priority": s["priority"],
                                          "Description": f"{s['story']} Why: {s['why']} Accepted when: {s['accept']}"} for s in backlog])
    _table(folder / "uat_pack.csv", [{"code": c.code, "rule": c.rule, "title": c.title, **asdict(c.loan), "expected": c.expect} for c in PACK])
    _table(folder / "traceability.csv", trace(backlog))
    return backlog

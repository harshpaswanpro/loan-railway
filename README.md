# Loan railway

> **Where do loans get stuck?** With the customer. 69% of checked applications went back for missing papers.

[![tests](https://github.com/harshpaswanpro/loan-railway/actions/workflows/ci.yml/badge.svg)](https://github.com/harshpaswanpro/loan-railway/actions/workflows/ci.yml)

Where do loan applications get stuck, and what should be built to fix it? This project follows **31,509 real applications** through a lender's process, tests the business rules on every one, and turns the findings into requirements, user stories and an acceptance test pack.

**[Open the live page](https://harshpaswanpro.github.io/loan-railway/)**: a 3D model railway where every train is a real application.

![A tour of the page](assets/tour.gif)

## What it found

The data is a public log of 1.2 million steps from a Dutch lender in 2016.

**1. Paid loans mostly wait for the customer.** An average paid loan took 18.1 days. It spent 9.7 waiting for the customer's first reply, 4.1 waiting for missing papers and 2.9 being checked.

![Where the time goes](assets/time.png)

**2. 69% of checked applications were sent back for missing papers.** Loans that were right first time were paid in 11.1 days, in the middle case. One trip back made it 14.6 days, and two made it 19.5.

![What each trip back costs](assets/send_backs.png)

**3. If half of those trips were avoided, the middle case would drop from 14.8 to between 13.0 and 13.4 days.** This is an estimate. The slow end removes only the time spent waiting for papers. The fast end also assumes those files would then be checked as quickly as the clean ones.

**4. The day to call a silent customer is day 14.** I chose it on January to June: the first day when two in three of the silent customers ended up cancelled. On later applications it held, at 67% of 6,646.

![Silence](assets/silence.png)

**5. Three of eight business rules are broken.**

| Rule | Tested | Broken |
|---|---|---|
| An application ends once | 31,411 | 1 |
| A paid loan has exactly one accepted offer | 17,228 | 0 |
| An offer is accepted only after it was sent and came back signed | 17,228 | 0 |
| Payment is released within one minute of the accepted offer | 17,228 | 0 |
| When an application ends, no offer stays open | 42,815 | 0 |
| The instalments add up to at least the amount lent | 42,995 | 0 |
| Papers marked missing are checked again before payment | 12,647 | **4,937** |
| The person who made the offer does not approve the payment | 17,228 | **77** |

## The paperwork

The code writes these from the results, so the numbers always match.

- [**Business requirements**](requirements/BRD.md): the problem, goals, scope, process diagram, requirements and open questions
- [**User stories**](requirements/user_stories.csv): eight stories with acceptance criteria, laid out for a Jira CSV import
- [**Acceptance test pack**](requirements/uat_pack.csv): 12 loans and the answer each should get
- [**Traceability**](requirements/traceability.csv): which test covers which requirement. The build stops if a test has no requirement

## Does the test pack work?

The pack checks a small eligibility engine for Indian microfinance loans: household income up to ₹3,00,000 a year, repayments up to half of income, no collateral, a Key Facts Statement and a cooling-off period.

I broke the engine in ten ways, such as "refuses a household at exactly 50%" or "forgets the gold loan". The first three test cases, one for each answer, catch **1 of 10**. All 12 catch **10 of 10**, because they sit right on the limits.

## What you can do on the page

- **Take the tour**, or pick any train and ride along with it
- **Change the timetable:** avoid some of the send-backs and watch the red ring empty
- **Find the bug:** one rule is wired wrong. Send test loans until you know which
- **Read the rule tests and the stories**

It works with a keyboard, on a phone, and with reduced motion turned on. The 3D is plain WebGL with no libraries.

## What this does not show

- The lender is **Dutch and not a microfinance company**. The method carries over to India. The numbers do not.
- The log does not include the bank's own policy. The eight rules are ones I would expect, and a broken rule is a question to ask, not proof of a mistake.
- Applications that were sent back were paid more often than those that were not, because refusals often come at the first check. That does not make sending back a good thing.
- Old data shows whom to call, not how many calls would work. That needs a trial.
- The eligibility engine is a short practice version of the RBI rules, not legal advice.

## Run it

```bash
pip install -e ".[dev]"
loanline fetch    # downloads the log (29.7 MB) and checks it
loanline run      # analysis, rule tests, requirements/, assets/ and docs/index.html, in under a minute
pytest            # 64 tests, on small hand-made logs
```

Or with Docker: `docker build -t loanline . && docker run --rm loanline`

| Path | What it holds |
|---|---|
| `config.yml` | Every setting, including the RBI limits |
| `src/loanline/source.py` | Downloads the log, checks it and reads it one application at a time |
| `src/loanline/tables.sql` | Turns steps into journeys, offers and stages, in DuckDB SQL |
| `src/loanline/findings.py` | Time split, send-backs, the estimate and the reminder day |
| `src/loanline/acceptance.py` | The eight rules as SQL tests |
| `src/loanline/policy.py` | The eligibility engine, its ten broken versions and the test pack |
| `src/loanline/paperwork.py` | Writes the requirements |
| `src/loanline/site.py`, `site.html` | The 3D page |

GitHub runs the code checks and tests on Python 3.11 and 3.13 on each push. The page repeats the eligibility rules in JavaScript. I compared the two on 3,000 random loans, right and broken versions alike, and all 33,000 answers matched.

## Credit

Boudewijn van Dongen, *BPI Challenge 2017*, Eindhoven University of Technology, [4TU.ResearchData](https://doi.org/10.4121/uuid:5f3067df-f10b-45da-b98b-86ae4c7a310b). For non-commercial use, with credit. The log itself is [not stored here](data/README.md).

Rules: Reserve Bank of India, [Microfinance Loans Directions, 2022](https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12256) and [Digital Lending Directions, 2025](https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12848), read on 23 December 2026.

The code is under the MIT License. This is a personal practice project, not connected to any lender.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.

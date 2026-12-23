# Business requirements: a loan line with fewer stops

Written by `loanline run` from the results. A practice document for a made-up lender. It is not the work of, or approved by, any real company.

## 1. The problem

Of 31,509 applications, 17,228 were paid and 10,431 were cancelled. A paid loan took 14.8 days in the middle case. On average it spent 9.7 days waiting for the customer's first reply, 4.1 days waiting for missing papers and 2.9 days being checked.

## 2. Goals

| Goal | Today | Target | How it is measured |
|---|---|---|---|
| Fewer files sent back | 69% of checked files | Half of today's | Files with a Papers missing status |
| Faster payout | 14.8 days | 13.0 to 13.4 days, if half the send-backs go away | Middle case, application to payment |
| Fewer silent endings | 5,102 in the later months | To be set after a trial | Cancelled with no papers returned |

The payout target is an estimate. The reminder has no target, because old data cannot show what a reminder would have changed.

## 3. In scope

Application, offer, papers, checks, payment and the rules between them.

## 4. Out of scope

Credit scoring, collections, accounting, and connections to identity or payment services.

## 5. Process

```mermaid
flowchart LR
  A[Application and offer] --> B[Waiting for customer]
  B --> C[Checking papers]
  C -->|something missing| D[Papers missing]
  D --> C
  C --> P((Paid))
  C --> X((Denied))
  B -->|silent for 31 days| S((Cancelled))
  D -.->|seen in the data, blocked by US-03| P
```

## 6. Requirements

### US-01 Papers checklist before the first check (Must)

As a borrower, I want to see exactly which papers my loan needs before I send them, so that my application is not sent back.

**Why:** 69% of checked applications were sent back for missing papers.

**Accepted when:** Given a loan type, when the borrower opens the upload page, then every required paper is listed. Given a required paper is missing, when they press Send, then the missing paper is named and nothing is sent.

**Tests:** to be written when the screen is designed

### US-02 Reminder on day 14 of silence (Must)

As a loan officer, I want a call list of customers who have not answered their offer, so that I reach them before the timer closes it.

**Why:** In the later months, 67% of customers still silent on day 14 ended up cancelled.

**Accepted when:** Given an offer was sent 14 days ago and no papers came back, when the daily job runs, then the customer is on the call list. Given papers have arrived, then the customer is not on the list.

**Tests:** to be written when the screen is designed

### US-03 No payment while papers are marked missing (Must)

As a credit manager, I want payment blocked until missing papers are checked again, so that no loan is paid on an incomplete file.

**Why:** 4,937 of 12,647 loans that were sent back were paid with no new check recorded.

**Accepted when:** Given the status is Papers missing, when someone releases payment, then it is refused with the reason. Given a new check is recorded, then payment is allowed.

**Tests:** AT-07

### US-04 Two people for every payment (Must)

As an auditor, I want the maker of an offer kept from approving its payment, so that one person cannot pay out alone.

**Why:** 77 of 17,228 payments were approved by the person who made the offer.

**Accepted when:** Given I made the offer, when I open the payment screen, then Approve is off and says why.

**Tests:** AT-08

### US-05 Eligibility limits kept in settings (Must)

As a policy owner, I want the income limit and repayment cap in settings with a version, so that a rule change needs no code change.

**Why:** RBI sets the household income limit and the 50% repayment cap, and can change them.

**Accepted when:** Given a household exactly on a limit, then the loan passes that rule. Given it is one step over, then it does not. Given old loans of any kind, then their repayments are counted.

**Tests:** UAT-01, UAT-02, UAT-03, UAT-04, UAT-05, UAT-06, UAT-07, UAT-08, UAT-09, UAT-10

### US-06 Key facts and a way out (Must)

As a borrower, I want the key facts before I sign and at least a day to change my mind, so that I am not trapped in a loan.

**Why:** RBI's Digital Lending Directions ask for a Key Facts Statement and a cooling-off period of at least one day.

**Accepted when:** Given no Key Facts Statement was given, then payment is refused. Given a cooling-off period under one day, then the product cannot be saved.

**Tests:** UAT-11, UAT-12

### US-07 Who is holding this loan? (Should)

As a branch manager, I want each open loan to show who must act next and for how long, so that I chase the right person.

**Why:** A paid loan spent 13.8 of 18.1 days waiting for the customer.

**Accepted when:** Given any open loan, then the screen shows the stage, who must act and the days so far. The stage days add up to the age of the loan.

**Tests:** to be written when the screen is designed

### US-08 One ending only (Should)

As a report owner, I want an application to end once, so that totals are never counted twice.

**Why:** 1 application recorded its ending twice.

**Accepted when:** Given an application has ended, when another ending arrives, then it is refused and logged.

**Tests:** AT-01

## 7. Questions for the lender

1. Is a new check really skipped before those payments, or is it done and not recorded?
2. May one person make and approve a small loan?
3. Which papers are asked for most often, by loan type? The log does not say.
4. Who may change the limits in settings, and who approves the change?

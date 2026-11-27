# P31 — Package Note (Fiverr-ready)

**Gig title:** I will check your AI-generated analysis against your data — every claim verified, every error corrected

**What the client gets:** an AI-drafted analysis of their sales
year, then a human validation pass that re-checks every claim
against their own data — the draft first (fast, confident, and
labelled unverified), then the validated report: a claims register
showing which claims survived and which failed, with the true
number and the correction in plain English for every failure, a
live-formula Excel workbook (cover + claims register with
live-formula verdicts + monthly KPIs with MAXIFS / MINIFS /
AGGREGATE checks + category mix + data dictionary), and a 2-page
report PDF they can print or forward. Under it: a SQLite
star-schema database built from their daily sales lines, the SQL
that defines every KPI and recomputes every claim's true value
(monthly KPI table, MoM/YoY growth, channel and discount analysis,
category mix, claims-truth queries), the 3 charts, and a
verification suite that re-runs the whole proof. Delivered as a
GitHub repo they can re-run themselves on the next year's sales.

**Honest note (in the repo, stated plainly):** this is a sample
delivery on synthetic data — a fictional shop, Jhelum Store, 753
sale lines, 452 orders, 126 customers, Jan–Dec 2026, net revenue
PKR 4,462,886 at 22.85% gross margin. The skill and the method are
real, the business is not. The draft in the sample got 6 of 10
claims right and 4 wrong — it overstated revenue by PKR 220,596,
named the wrong top category and the wrong best month, and claimed
discounts lift basket value when they do the opposite — and the
report prints all four corrections instead of hiding them, because
that correction is the product. A real client's draft will fail
different claims, which is exactly why the validation step is
never skipped.

## Tiers (Hashir's band)

| Tier | Price | Delivery | Includes |
|---|---|---|---|
| Basic | $20 | 2 days | The AI draft + validated claims register for their sales file: 10 claims checked, each marked PASS / FAIL with the true number and a one-line correction, as a live-formula Excel workbook + 2-page PDF |
| Standard | $65 | 4 days | Everything in Basic + the SQLite database built from their daily sales lines (star schema), the SQL query pack (monthly KPI table, MoM/YoY growth, channel and discount analysis, category mix, claims-truth queries), the full workbook (cover + claims register + monthly KPIs + category mix + data dictionary), the 3 charts, the data-quality checks as code |
| Premium | $140 | 6 days | Everything in Standard + a second validation run after they send the next month's sales — to show the draft and the register updating, a short "what the AI gets wrong on your data" note naming the recurring mistake pattern in their own numbers, 1 revision round |

**What's NOT included:** the client's sales data itself (this
service validates the analysis from the sales export they share —
a sample month's file is enough to start); a live AI subscription
or API key (this service runs the draft step with the included
script on their file — the client's own AI tool, if they have one,
can supply the draft instead and this service validates it the
same way); changing their numbers for them (this service shows
what is true and what the draft got wrong — setting new targets
or prices is their call); accounting or tax advice (this service
reports revenue, margin and returns as the sales lines state
them — the books stay with their accountant).

**Delivery time note:** counts from the day the client shares the
sales export (or a sample of it), not from order placement.

**Proof this service works:** this repo's SAMPLE — 753 sale lines,
452 orders, 126 customers, Jan–Dec 2026, net revenue PKR 4,462,886
(list PKR 4,683,482 − discounts PKR 26,885 − returns PKR 193,710),
gross profit PKR 1,019,717 at 22.85% margin, best month March PKR
498,736, weakest June PKR 288,513, H2 beat H1 by 3.3%, Electronics
42.1% of revenue at 19.9% margin, Online 249 orders vs the Store's
203 but the Store ahead on money (PKR 2,560,396 vs PKR 1,902,491),
discounted lines averaging PKR 3,542 against PKR 6,566 full-price,
repeat rate climbed from 0% to 78.4%, a 6 PASS / 4 FAIL claims
register with every correction stated, a verified 2-page report
PDF, a workbook whose formulas were recalculated in LibreOffice
with zero error values, and a full verification suite passing.

# P31 — AI-Assisted Data Analysis Pack: AI speed, with numbers you can trust

**Client (SAMPLE):** Jhelum Store — fictional neighbourhood general store, Jhelum
· **Year:** 2026 · **Status: SAMPLE delivery on synthetic data**
**Tools:** SQL (SQLite, star schema) · Python (data + validation) · Excel (live formulas)
**Deliverable:** `outputs/ai_assisted_analysis_SAMPLE.xlsx` +
`outputs/ai_assisted_analysis_SAMPLE.pdf` + `outputs/claims_register.md` — an
AI-drafted analysis of the shop's year, with every claim re-checked against the
data and the four wrong ones corrected in plain English

> ⚠️ **What this is and is not.** Jhelum Store, the customers, the
> products and the 753 sale lines are synthetic SAMPLE data,
> generated in this repo with a fixed seed — not a real shop's
> books. The AI draft was machine-drafted by the included script
> (`src/draft_claims.py`), in the confident style of an AI assistant,
> and every claim was human-validated by code
> (`src/validate_claims.py`): recomputed from the database AND
> independently from the raw files, with the two required to agree
> before any verdict is given. What is real is the method: draft
> fast, then prove every number before anyone acts on it.

## Business question it answers

> "AI speed, with numbers I can trust."

A shop owner who has tried an AI assistant knows the pattern: the
answer arrives in seconds, sounds certain, and is sometimes wrong
in ways that cost money. This delivery is the honest version of
that service — the AI draft first, then a validation pass that
re-checks every claim against the loaded sales data and prints the
corrections. The client gets the speed AND the true numbers, and
can see exactly which claims survived and which did not.

## The method (plainly stated)

**Ingest:** 1 SAMPLE file — `daily_sales.csv` (753 sale lines,
Jan–Dec 2026) — plus `monthly_prior_year.csv` (2025 monthly totals,
so YoY is computed, not typed) — loaded verbatim into staging,
then typed into the star schema (`dim_product`, `dim_customer`,
`fact_sales`).

**Draft:** `src/draft_claims.py` plays the AI assistant: ten
confident claims about the year (growth %, top category, best
month, channel winner, discount effect, weekend effect, returns,
margin, repeat customers). The output is labelled UNVERIFIED in
the file itself — it is a first pass, not a finding.

**Validate:** `src/validate_claims.py` recomputes every claim's
true value twice — once from the database via
`sql/05_claims_truth.sql`, once from the raw CSVs in plain Python —
and the two must agree before any verdict is given. Each claim is
marked PASS / FAIL with the true value and a correction in plain
English, in `outputs/claims_register.csv` + `.md`.

**Define:** net revenue = gross sales after discount − returns
(a returned line earns nothing); list total = net + discounts +
returns, so the money reconciles end to end. Top category means
top by net revenue — most sale lines is a different question, and
the draft confused the two. Best month means best by net revenue,
not latest. A discount claim is judged on the amount actually
paid, not the list price.

**Limits, stated upfront:** this is SAMPLE data — a fictional
retailer, one year only, 753 lines. A real pack runs the same two
steps on the client's own sales export; the draft's mistakes will
be different, because they depend on that client's data — which is
exactly why the validation step exists and is never skipped.

## What is inside

| File | What it does |
|---|---|
| `outputs/ai_assisted_analysis_SAMPLE.xlsx` | The deliverable: Cover + Claims Register (live-formula verdicts) + Monthly KPIs (MAXIFS / MINIFS / AGGREGATE checks) + Category Mix + Data Dictionary |
| `outputs/ai_assisted_analysis_SAMPLE.pdf` | The 2-page validated report: headline numbers, the claims register, the year in numbers, what the corrections change |
| `outputs/claims_register.csv` + `.md` | One row per claim: draft value, true value, verdict, correction |
| `outputs/draft_claims.json` + `.md` | The AI draft itself, labelled UNVERIFIED — the "before" picture |
| `outputs/summary.json` | Machine-readable headline numbers + monthly/category/channel tables |
| `outputs/monthly_revenue.png` | Net revenue by month — March highlighted as best |
| `outputs/category_mix.png` | Annual net-revenue share by category (donut) |
| `outputs/claims_score.png` | Draft vs true for the two money claims the draft got wrong |
| `data/raw/daily_sales.csv` (753 lines) | The SAMPLE sale lines, Jan–Dec 2026 |
| `data/raw/monthly_prior_year.csv` (12 rows) | 2025 monthly totals for YoY |
| `data/raw/data_manifest.json` | Counts + the plan the checks verify against |
| `data/processed/jhelum.db` | The built database: staging + star schema + monthly_kpi + category_monthly (NOT committed; rebuilds from the scripts) |
| `data/README.md` | Data dictionary + the plan behind the numbers |
| `data/schema.sql` | Staging + star schema |
| `sql/01_monthly_kpi.sql` | The KPI table — the definition of every KPI in the pack |
| `sql/02_growth.sql` | MoM and YoY growth + the H2 vs H1 comparison |
| `sql/03_channel_discount.sql` | Channel performance, discount effect, weekend vs weekday |
| `sql/04_category_mix.sql` | Category mix by month + annual |
| `sql/05_claims_truth.sql` | The true value of every draft claim, recomputed from the DB |
| `src/generate_data.py` | Generates the SAMPLE files (seed 31, deterministic) |
| `src/load_data.py` | Loads the files into SQLite, builds the KPI tables |
| `src/draft_claims.py` | Writes the 10-claim AI draft (UNVERIFIED) |
| `src/validate_claims.py` | Validates every claim twice → claims register + summary.json |
| `src/build_charts.py` | The 3 preview charts (matplotlib renders) |
| `src/build_workbook.py` | Builds the workbook: 5 sheets, live formulas |
| `src/build_report.py` | Builds the 2-page report PDF |
| `src/checks.py` | Verification suite — 216 automated checks, all passing (incl. LibreOffice recalc) |
| `requirements.txt` | Pinned: `openpyxl==3.1.2`, `reportlab==5.0.1`, `matplotlib==3.8.4` (Python 3.12) |

## How it fits together

```
data/raw/daily_sales.csv (753) ──▶ stg_daily_sales ──▶ fact_sales (753)
data/raw/monthly_prior_year.csv (12) ──▶ stg_prior_year ──▶ monthly_prior_year (12)
        (src/load_data.py: load -> type -> star schema, data/schema.sql)
                                  │
                                  ▼
               sql/01_monthly_kpi.sql ──▶ monthly_kpi (12 months)
               sql/04_category_mix.sql ──▶ category_monthly (60 rows)
                                  │
                                  ▼
               src/draft_claims.py ──▶ outputs/draft_claims.json (UNVERIFIED)
                                  │
                                  ▼
               src/validate_claims.py ──▶ outputs/claims_register.csv/.md
                     (truth from sql/05_claims_truth.sql AND from the raw
                      CSVs in Python — the two must agree)
                                  │
                                  ▼
               src/build_charts.py ──▶ 3 preview PNGs
               src/build_workbook.py ──▶ ai_assisted_analysis_SAMPLE.xlsx
               src/build_report.py   ──▶ ai_assisted_analysis_SAMPLE.pdf (2 pages)
                                  ▲ src/checks.py verifies all of it (incl. LibreOffice recalc)
```

## Headline numbers (SAMPLE — Jhelum Store, Jan–Dec 2026)

- **Net revenue PKR 4,462,886 · list total PKR 4,683,482 · discounts PKR 26,885 · returns PKR 193,710 (4.16%)**
- **452 orders · 753 sale lines · 126 customers · average order value PKR 9,874**
- **Gross profit PKR 1,019,717 · gross margin 22.85%**
- **Best month March PKR 498,736 · weakest June PKR 288,513 — a PKR 210,223 swing**
- **H2 revenue beat H1 by 3.3% (PKR 2,267,194 vs PKR 2,195,693)**
- **AI claims validated: 6 PASS / 4 FAIL**

## The claims register — draft vs true

| Claim | Draft said | True value | Verdict |
|---|---|---|---|
| C1 Total net revenue 2026 | PKR 4,683,482 | PKR 4,462,886 | **FAIL** |
| C2 Second-half growth | +3.3% | +3.3% | **PASS** |
| C3 Top category | Groceries | Electronics | **FAIL** |
| C4 Best month | December 2026 | March 2026 | **FAIL** |
| C5 Biggest channel | Online (by orders) | Online (by orders) | **PASS** |
| C6 Discount effect | PKR 6,184 per line | PKR 3,542 per line | **FAIL** |
| C7 Weekday vs weekend | 78.5% | 78.5% | **PASS** |
| C8 Returns rate | 4.2% | 4.2% | **PASS** |
| C9 Highest-margin category | 35.8% | 35.8% | **PASS** |
| C10 Repeat customers | 78.4% (Dec) | 78.4% (Dec) | **PASS** |

The four failures, in one line each:

- **C1 — revenue overstated by PKR 220,596.** The draft quoted the list
  total and never subtracted discounts (PKR 26,885) or returns
  (PKR 193,710). A manager budgeting on the draft's number would
  plan on money the shop never kept.
- **C3 — wrong top category.** Groceries has the most sale lines (291
  of 753), but Electronics earns the most money — PKR 1,879,092
  against Groceries' PKR 868,023. Lines are not money; stocking
  decisions follow revenue, not line count.
- **C4 — wrong best month.** December made PKR 408,065; March made
  PKR 498,736, the year's best by PKR 90,671. The draft assumed the
  latest month was the best — recency bias, stated as fact.
- **C6 — discounts don't lift basket value here.** Discounted lines
  average PKR 3,542 per line, less than full-price lines at
  PKR 6,566. Discounts go mostly to cheap Groceries lines, so they
  pull the average down. The draft quoted the overall average
  (PKR 6,184) as if it were the discounted average.

What the draft got right matters too: H2 did beat H1 (+3.3%),
returns are under control at 4.2%, Clothing really is the
highest-margin category (35.8%), weekdays really do carry 78.5% of
revenue, and the repeat rate really did climb from 0% in January to
78.4% in December. The point of the pack is not that AI is useless
— six of ten claims survived — it is that nobody should have to
guess which six.

## Monthly revenue

| Month | Orders | Net revenue (PKR) | Margin | Returns | Repeat rate |
|---|---|---|---|---|---|
| January | 33 | 320,161 | 22.3% | 4.1% | 0% |
| February | 29 | 339,825 | 23.2% | 2.8% | 50% |
| March | 36 | 498,736 | 21.9% | 3.8% | 65% |
| April | 35 | 340,085 | 22.7% | 1.3% | 48% |
| May | 38 | 408,373 | 23.2% | 7.9% | 67% |
| June | 34 | 288,513 | 24.3% | 5.3% | 66% |
| July | 39 | 332,069 | 23.2% | 2.4% | 44% |
| August | 40 | 338,761 | 23.1% | 13.8% | 71% |
| September | 30 | 348,063 | 21.2% | 2.0% | 61% |
| October | 48 | 390,289 | 21.5% | 1.7% | 76% |
| November | 50 | 449,947 | 24.6% | 4.1% | 79% |
| December | 40 | 408,065 | 23.3% | 0.0% | 78% |
| **2026 total** | **452** | **4,462,886** | **22.9%** | **4.2%** | — |

August's 13.8% returns rate is the year's spike — 6 returned lines
worth PKR 54,406, the largest a PKR 21,068 Home & Kitchen line, not
a broad quality problem (only 32 lines came back all year).
December had no returns at all.

## Category mix (annual)

| Category | Lines | Net revenue (PKR) | Share | Margin |
|---|---|---|---|---|
| Electronics | 113 | 1,879,092 | 42.1% | 19.9% |
| Home & Kitchen | 141 | 1,088,945 | 24.4% | 27.6% |
| Groceries | 291 | 868,023 | 19.5% | 14.4% |
| Clothing | 116 | 475,168 | 10.6% | 35.8% |
| Beauty & Care | 92 | 151,658 | 3.4% | 33.8% |

Electronics carries the shop — 42% of revenue at 20% margin —
which is why the blended margin sits at ~23% and why the draft's
"Groceries is the top category" would have pointed the owner at
the wrong shelf.

## Channels — the subtle one

Online brings more orders (249 vs 203 in the Store) but the Store
brings more money (PKR 2,560,396 vs PKR 1,902,491). The draft's
"Online is the biggest channel" is true on orders and wrong on
money — the register marks it PASS with the correction attached,
because "biggest" depends on the question asked. Growing Online
means growing its basket, not just its order count.

## Same logic, four ways — and they must agree

The headline numbers exist in four forms: the sale-line CSVs, the
SQL database, the workbook's formulas, and the report PDF (plus a
fifth, the claims register). `src/checks.py` recomputes all of them
from the raw files independently and compares them — a mistake in
any one shows up as a failure — including an independent
re-implementation of every claim's true value that must reproduce
the register row for row, and a LibreOffice recalculation of the
workbook: every verdict formula, every total, every MAXIFS /
MINIFS / AGGREGATE result matches the recompute exactly, with zero
error values.

## Reproduce it (2 minutes)

```bash
pip install -r requirements.txt
python3 src/generate_data.py   # SAMPLE files -> data/raw/
python3 src/load_data.py       # staging -> star schema -> data/processed/jhelum.db
python3 src/draft_claims.py    # the 10-claim AI draft -> outputs/ (UNVERIFIED)
python3 src/validate_claims.py # validate every claim twice -> claims register + summary.json
python3 src/build_charts.py    # 3 preview charts -> outputs/
python3 src/build_workbook.py  # outputs/ai_assisted_analysis_SAMPLE.xlsx
python3 src/build_report.py    # outputs/ai_assisted_analysis_SAMPLE.pdf (2 pages)
python3 src/checks.py          # verification suite — expect all passing
```

To reuse it for a real client: put their daily sales export in
place of the demo file (same column names, or update
`data/schema.sql` to their names), re-run steps 2–8 — the draft,
the register, the workbook and the PDF rebuild themselves from
the new lines, and the claims that fail will be different, because
they depend on that client's data. The `.db` file is never
committed; it rebuilds from the scripts.

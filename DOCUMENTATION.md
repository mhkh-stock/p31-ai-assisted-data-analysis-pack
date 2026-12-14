# P31 — AI-Assisted Data Analysis Pack: Full Documentation

I am Muhammad Hashir. I built this project as a sample delivery for a service I offer shop owners: take a fast AI-drafted analysis of their sales year, then re-check every claim in it against their own data before anyone acts on it.

This document explains the whole project in order. It covers the problem, the data, the draft, the validation, the calculations, the checks, and the limits. Every number in this document comes from the code or the data in this repo. I checked each number before writing it.

One warning first, because it matters. Jhelum Store is not a real shop. The customers, the products, and the 753 sale lines are synthetic SAMPLE data. I generated them in this repo with a fixed seed. The draft is also not the output of a live AI service. No API key and no network call are involved anywhere in this pack. The included script `src/draft_claims.py` plays the role of the AI assistant. It writes ten confident claims in that style, with four of them wrong through mistakes a fast draft really makes. The validation step is the real product here. It recomputes every claim from the data, twice, and prints which claims survived and which did not.

## 1. Overview

This project answers one question for a shop owner who has tried an AI assistant on their sales file: which of these confident numbers can I trust?

The pack has two halves. The first half is the draft. `src/draft_claims.py` writes ten claims about the shop's year: total revenue, second-half growth, top category, best month, biggest channel, discount effect, weekday share, returns rate, highest-margin category, and repeat customers. The draft file is labelled UNVERIFIED in the file itself. It is a first pass, not a finding.

The second half is the validation. `src/validate_claims.py` recomputes the true value of every claim two independent ways. Once from the SQLite database, through `sql/05_claims_truth.sql`. Once from the raw CSV files, in plain Python. The two must agree before any verdict is given. Each claim is then marked PASS or FAIL, with the true value and a correction in plain English.

The sample result is 6 PASS and 4 FAIL. The draft overstated net revenue by PKR 220,596. It named the wrong top category and the wrong best month. It claimed discounts lift basket value when they do the opposite in this data. Six claims survived exactly as drafted. The point of the pack is not that the draft is useless. The point is that nobody should have to guess which six to believe.

Under those two halves sits a normal data pipeline:

- A SQLite star schema built from the daily sale lines: staging tables, `dim_product`, `dim_customer`, `fact_sales`, plus a monthly KPI table and a category-by-month table.
- Five SQL files that define every KPI and recompute every claim's true value.
- A 5-sheet Excel workbook whose verdict column is a live formula, so the workbook proves the verdicts itself.
- A 2-page PDF report with the headline numbers, the claims register, and the year in numbers.
- Three charts, a machine-readable JSON summary, and 216 automated checks.

The headline numbers for the sample year, Jan–Dec 2026: net revenue PKR 4,462,886 on 452 orders and 753 sale lines, from 126 customers. Gross profit PKR 1,019,717, a margin of 22.85%. Best month March at PKR 498,736. Weakest month June at PKR 288,513.

The tools are plain on purpose:

- Python 3.12. `openpyxl` for the workbook, `reportlab` for the PDF, and `matplotlib` for the charts. All three are pinned in `requirements.txt`.
- SQL on SQLite through Python's built-in `sqlite3` module. No database server.
- No pandas. The pipeline is SQL plus the Python standard library.

There is no server, no paid service, and no live AI call in this project. Section 12 states what that means for a real client.

## 2. Business problem

A shop owner who has tried an AI assistant knows the pattern. The answer arrives in seconds. It sounds certain. And it is sometimes wrong in ways that cost money.

The dangerous errors are not random. They are definition errors. The draft quotes the list total as revenue, because it never subtracts discounts or returns. It calls the category with the most sale lines the top category, as if lines were money. It assumes the latest month was the best month, because December feels like the peak. It quotes the overall average line value as the average for discounted lines, as if discounts must lift basket value. Each error is plausible. Each one changes what a manager would do next: budget on money the shop never kept, stock the wrong shelf, plan around the wrong month, or discount harder on the lines that already earn least.

The business question behind this project is:

> "AI speed, with numbers I can trust."

That gave me five requirements for the build:

1. **Draft first, labelled honestly.** The fast first pass is kept, not hidden. It is labelled UNVERIFIED so nobody quotes it by mistake.
2. **Every claim re-checked.** Not sampled, not spot-checked. All ten claims, each recomputed from the loaded sales data.
3. **Checked twice, two ways.** The true value comes from the database through SQL and from the raw files through Python. If the two disagree, no verdict is given. A bug in one path cannot quietly become the truth.
4. **Corrections in plain English.** Every FAIL states the true number and what the draft counted wrongly. A red mark with no explanation is not advice.
5. **Proof the numbers agree everywhere.** The same totals live in the CSV files, the database, the workbook formulas, and the PDF. The checks recompute all of them and compare.

One more requirement sits under all five: definitions are stated before verdicts. Net revenue means gross sales after discount, minus returns. Top category means top by net revenue. Best month means best by net revenue, not latest. A discount claim is judged on the amount actually paid, not the list price. Most draft errors are definition errors, so the definitions are part of the product.

## 3. What it delivers

The deliverables are a claims register, a live-formula Excel workbook, and a 2-page PDF report, backed by three charts, a JSON summary, the draft itself, and the database with its SQL.

An honest note on where the files live. The workbook, the PDF, the charts, the register, the draft, and the JSON summary are in this GitHub repo, along with the raw data and every script. The one file that stays out of the repo is the database, `data/processed/jhelum.db`. The `.gitignore` excludes `*.db`, because the database rebuilds from the scripts in seconds. Section 13 lists exactly what is in the repo and what is local-only.

**The claims register** (`outputs/claims_register.csv` and `outputs/claims_register.md`) is the core deliverable. One row per claim: the claim, what the draft said, the true value, the verdict, and the correction. The result is 6 PASS and 4 FAIL. The four failures are C1 (revenue), C3 (top category), C4 (best month), and C6 (discount effect). Section 11 gives the full table.

**The draft** (`outputs/draft_claims.json` and `outputs/draft_claims.md`) is the "before" picture. Ten claims, labelled UNVERIFIED, each with its draft value in machine-readable form. Keeping the draft in the delivery matters. The client can see exactly what changed and why.

**The Excel workbook** (`outputs/ai_assisted_analysis_SAMPLE.xlsx`, 5 sheets) carries:

- **Cover.** What the pack is, the SAMPLE note, and 10 headline numbers as values.
- **Claims Register.** The 10 claims with draft value, true value, tolerance, and a verdict column that is a live formula. Change a draft or true value and the verdict recomputes. PASS and FAIL counts below the table are COUNTIF formulas.
- **Monthly.** 12 months of KPIs as values, a totals row of SUM formulas, margin and average-order-value formulas, month-on-month growth formulas, and a live-checks block using MAXIFS, MINIFS, and AGGREGATE.
- **Category Mix.** Annual revenue by category as values, with share formulas and an AGGREGATE total.
- **Data Dictionary.** Every column in the source files and the workbook, defined.

**The PDF report** (`outputs/ai_assisted_analysis_SAMPLE.pdf`, 2 pages, A4) carries, in order: the SAMPLE honesty box, the validated headline numbers, the claims register table, the draft-versus-true chart for the two money claims the draft got wrong, the monthly table, the monthly revenue chart, what the corrections change, and the method. Every number in the report comes from `outputs/summary.json`, which comes from the validated database. Nothing is typed into the narrative.

**The three charts** are `monthly_revenue.png` (net revenue by month, March highlighted as best), `category_mix.png` (annual net-revenue share by category, a donut), and `claims_score.png` (draft against true for C1 revenue and C6 discount average).

**The JSON summary** (`outputs/summary.json`) holds the headline numbers, the full claims register, the monthly KPI table, the category table, the channel split, and the discount averages in machine-readable form. The charts, workbook, and report all read it, so the numbers are computed once.

**Checks.** `src/checks.py` runs 216 checks over the raw files, the database, the register, the workbook recalculated in LibreOffice, the PDF, and the README. All 216 pass. Section 9 lists what they cover.

**Package note.** `PACKAGE-NOTE.md` describes how I sell this as a service, with three tiers. That file is about the offer, not the build, so I only mention it here and in the file list.

What this project does not deliver is just as clear. It does not include a live AI subscription or API key. It does not change the client's numbers, set prices, or give accounting advice. It validates the analysis. Section 12 covers these limits in full.

## 4. Data

The data is synthetic SAMPLE data. I generated it with `src/generate_data.py`, seed 31, deterministic. Re-running the generator regenerates byte-identical files. I verified that on a clean copy. Jhelum Store is a fictional neighbourhood general store. Nothing here is a real shop's books.

There are two raw files, plus a manifest:

| File | Rows | What it holds |
|---|---|---|
| `data/raw/daily_sales.csv` | 753 | One row per sale line, Jan–Dec 2026 |
| `data/raw/monthly_prior_year.csv` | 12 | 2025 monthly totals, so year-on-year growth is computed, not typed |
| `data/raw/data_manifest.json` | — | The seed, the monthly plan, and the totals the checks verify against |

The grain of `daily_sales.csv` is one row per sale line. An order has 1 to 3 lines: 207 orders have 1 line, 189 have 2, and 56 have 3. That gives 452 orders from 753 lines. The 13 columns are:

| Column | Meaning |
|---|---|
| `order_id` | The order the line belongs to, for example `ORD-20260102-0010` |
| `sale_date` | Sale date, ISO format. The lines run from 2 January to 30 December 2026 |
| `customer_id` | Customer, `CUST-nnn`. 126 customers bought in 2026 |
| `customer_type` | `new` on a customer's first order, `repeat` on every later order |
| `channel` | `Store` or `Online` |
| `product` / `category` | 25 products in 5 categories: Groceries, Electronics, Home & Kitchen, Clothing, Beauty & Care |
| `qty` | Units on the line, 1 to 4 |
| `unit_price_pkr` | List price per unit, before discount |
| `unit_cost_pkr` | Cost per unit: list price times one minus the category margin, jittered by up to 2% |
| `discount_pct` | Discount on the line: 0, 5, or 10 |
| `line_amount_pkr` | Amount paid: qty times unit price times one minus discount |
| `returned` | 1 when the line was returned in full. A returned line earns nothing |

The generator works from a management plan. Each month has a planned revenue and a demand multiplier. March plans PKR 450,000 at 1.10, the Eid bump. November plans PKR 420,000 at 1.05, the wedding-season peak. The generator keeps taking orders on random days until the month's net revenue reaches planned times multiplier. So the monthly shape is earned from the lines, not hand-typed. March ends as the year's best month at PKR 498,736. December is strong at PKR 408,065 but not best. That gap is what catches the draft's recency bias.

Three design choices in the data shape everything downstream, so I state them here:

- **Channels split by basket.** Online takes about 55% of orders but small, groceries-heavy baskets. The Store takes fewer orders and most of the big-ticket Electronics. So Online wins on order count, 249 against 203, and the Store wins on money, PKR 2,560,396 against PKR 1,902,491. Claim C5 turns on this.
- **Discounts sit on cheap lines.** 30% of Groceries lines get 5% or 10% off, against 5% of lines elsewhere. In the generated year, 95 lines are discounted and 76 of them are Groceries. Discounted lines average PKR 3,542 against PKR 6,566 for full-price lines. Claim C6 turns on this.
- **Margins differ by category.** Groceries 16%, Electronics 20%, Home & Kitchen 28%, Beauty & Care 34%, Clothing 36% at generation. After discount, returns, and cost jitter, the realised margins are Groceries 14.4%, Electronics 19.9%, Home & Kitchen 27.6%, Beauty & Care 33.8%, and Clothing 35.8%. The blended margin is 22.85%, because Electronics is 42.1% of revenue at about 20% margin.

Returns run at about 4% of lines by design. In the generated year, 32 lines came back, worth PKR 193,710. August is the spike: 6 returned lines worth PKR 54,406, a 13.8% returns rate for the month. The largest is one Home & Kitchen line at PKR 21,068. No Electronics lines came back that month. December had no returns at all. The pack always shows the returns rate beside the line count, so a spike like August is read correctly.

The prior-year file holds 2025 monthly revenue, orders, and new customers. The 2025 revenue is the 2026 plan times 0.86, jittered by up to 6%. The 12 months total PKR 3,687,353. Every 2026 month beats its 2025 month, by 10.5% in June up to 31.5% in March. Those year-on-year figures come from `sql/02_growth.sql`, run read-only against the database.

`data/README.md` in the repo carries the same dictionary and the plan behind the numbers. I left it untouched when adding this document.

## 5. Architecture / pipeline

The pipeline has six stages: generate, load, draft, validate, deliver, verify. Each stage is one script, and each stage reads only what the stage before it wrote.

```text
src/generate_data.py --> data/raw/daily_sales.csv (753 lines)
                         data/raw/monthly_prior_year.csv (12 rows)
                         data/raw/data_manifest.json
                                    |
src/load_data.py --> staging (verbatim) --> dim_product / dim_customer
                     --> fact_sales (753) --> monthly_kpi (12)
                     --> category_monthly (60)
                                    |
src/draft_claims.py --> outputs/draft_claims.json (UNVERIFIED, 10 claims)
                                    |
src/validate_claims.py --> outputs/claims_register.csv / .md (6 PASS, 4 FAIL)
                           outputs/summary.json
                     (truth from sql/05_claims_truth.sql AND from the
                      raw CSVs in Python — the two must agree)
                                    |
src/build_charts.py   --> 3 charts
src/build_workbook.py --> ai_assisted_analysis_SAMPLE.xlsx (5 sheets)
src/build_report.py   --> ai_assisted_analysis_SAMPLE.pdf (2 pages)
                                    ^
                     src/checks.py verifies all of it (216 checks,
                     including a LibreOffice recalculation)
```

**Stage 1, generate (`src/generate_data.py`).** Writes the three raw files from seed 31. This stage exists only for the sample. On a real client job, the client's own sales export takes the place of `daily_sales.csv`, and this stage is skipped. I state that plainly because running the generator on a client folder would overwrite their file with sample data. Section 12 repeats the warning.

**Stage 2, load (`src/load_data.py`).** Checks that all five inputs exist before touching the database. Then it deletes any old database, runs `data/schema.sql`, loads both CSV files verbatim into staging tables as text, and types them into the star schema. Finally it runs `sql/01_monthly_kpi.sql` and `sql/04_category_mix.sql` to build the monthly KPI table and the category-by-month table. The other three SQL files are read-only analysis queries. They are not run by the loader.

**Stage 3, draft (`src/draft_claims.py`).** Reads the database and writes the ten claims. Six claims are computed correctly. Four are computed through a planted mistake: the list total as net revenue, the most-lines category as top category, the latest month as best month, and the overall average as the discounted average. Each claim record carries a `mistake` field naming the error, and the output is labelled UNVERIFIED. There is no network call and no API key in this stage. The script is a stand-in for a fast AI draft, and it says so in its own output.

**Stage 4, validate (`src/validate_claims.py`).** The heart of the pack. It computes every claim's true value from the raw CSV files in Python, and again from the database by running the ten queries in `sql/05_claims_truth.sql`. It asserts the two agree. Then it compares each draft value with the true value, inside a stated tolerance, and writes the register and `summary.json`. If the two truth paths disagree, the script stops with an assertion error and writes no verdicts. That is deliberate. A verdict built on a disputed truth is worse than no verdict.

**Stage 5, deliver.** The chart builder, workbook builder, and report builder read `outputs/summary.json` only. No builder re-types a number, and no builder queries the database. The workbook then proves the verdicts a second way, with live formulas over its own Claims Register sheet.

**Stage 6, verify.** `src/checks.py` recomputes everything from the raw CSV files on its own, without the pipeline code, and compares it against the database, the register, the workbook recalculated in LibreOffice, the PDF, and the README. Section 9 explains the checks.

The whole build is idempotent. Running the stages again rebuilds the database from the raw files and rewrites every output. The same raw files always produce the same numbers. I verified the full sequence on a clean copy with the database, workbook, PDF, and charts removed. The regenerated raw files and text outputs were byte-identical to the delivered ones, and all 216 checks passed.

## 6. Database design

The database is one SQLite file, `data/processed/jhelum.db`, with 8 tables. It is built by the scripts and never committed to the repo.

**Staging, 2 tables.** The CSV files exactly as exported, all text, with a 1-based row number.

| Table | Rows | What it holds |
|---|---|---|
| `stg_daily_sales` | 753 | The sale lines verbatim, 13 text columns plus row number |
| `stg_prior_year` | 12 | The 2025 monthly totals verbatim |

**Star schema, 3 tables.**

| Table | Rows | Grain and keys |
|---|---|---|
| `dim_product` | 25 | One row per product. Product name unique, category, average observed unit price, category margin |
| `dim_customer` | 126 | One row per customer. Customer ID unique, first order ID, first order date |
| `fact_sales` | 753 | One row per sale line. Order, date, month, customer and product keys, channel, qty, prices, discount, list amount, discount amount, line amount, gross profit, returned flag |

**Analysis tables, 3 tables.**

| Table | Rows | What it holds |
|---|---|---|
| `monthly_prior_year` | 12 | Typed 2025 totals: month, revenue, orders, new customers |
| `monthly_kpi` | 12 | One row per month: orders, list total, discounts, gross sales, returns, net revenue, gross profit, margin, returns rate, average order value, new, repeat and active customers, repeat rate, sale lines, returned lines, discounted lines |
| `category_monthly` | 60 | One row per month and category (12 times 5): sale lines, net revenue, gross profit |

The fact table carries the measures and the two dimension keys. `fact_sales.customer_key` references `dim_customer` and `fact_sales.product_key` references `dim_product`. Those foreign keys are declared in `data/schema.sql`. One honest note: the loader does not switch on SQLite foreign-key enforcement, so the declarations document the relationships rather than police them. In practice the fact rows are built by joining staging to the dimensions, so every key matches by construction, and a foreign-key check on the delivered database returns no violations.

Two more honest notes on the schema. First, `monthly_kpi` and `category_monthly` are built with `CREATE TABLE AS SELECT`. That form carries no primary key and no constraints. The grain is right — one row per month, one row per month and category — and the checks prove the row counts, but the tables do not enforce the grain themselves. Second, two dimension columns are descriptive only. `dim_product.base_price_pkr` is the average observed unit price for the product, not a catalogue base price, and `dim_product.margin_pct` is the category margin from the generator design. No downstream query uses either column. The realised margins in the report are computed from the fact table, line by line.

## 7. Transformation & analysis logic

Every rule below is in the code. I describe them in the order the pipeline applies them.

**Money definitions.** These four definitions carry the whole pack:

- List amount = qty times unit price. No discount.
- Discount amount = list amount times discount percent over 100.
- Line amount = list amount minus discount amount. This is the amount paid.
- Net revenue = line amounts of kept lines only. A returned line earns nothing.

So the money reconciles end to end: list total PKR 4,683,482 equals net revenue PKR 4,462,886 plus discounts PKR 26,885 plus returns PKR 193,710. Gross sales after discount are PKR 4,656,597. Gross profit is line amount minus qty times unit cost, summed over kept lines only: PKR 1,019,717. Gross margin is gross profit over net revenue: 22.85%. Returns rate is returns over gross sales: 4.16%. Average order value is net revenue over all 452 orders: PKR 9,873.64. That denominator includes 6 orders whose every line came back. I state that because it pulls the average down slightly, and a reader should know.

**Monthly KPIs (`sql/01_monthly_kpi.sql`).** This file is the definition of every KPI in the pack. Orders are distinct order IDs in the month, returned lines included. New customers are customers whose first order falls in the month. Repeat customers are distinct customers ordering in the month whose first order was earlier. Active customers are new plus repeat. Repeat rate is repeat over active. January's repeat rate is 0% by construction: it is the first month in the data, so every January customer is new. By December the repeat rate is 78.4%, 29 repeat customers of 37 active. The 12 new-customer counts sum to 126, the full customer base.

**Growth (`sql/02_growth.sql`).** Month-on-month growth uses the SQL `LAG` window function on net revenue. Year-on-year joins each 2026 month to the same month in `monthly_prior_year`. The half-year comparison splits the months present in `monthly_kpi` into two halves. For 12 months, H1 is January to June and H2 is July to December. H1 net revenue is PKR 2,195,693 and H2 is PKR 2,267,194, growth of 3.26%, reported as 3.3%. The split is computed from the month list, not written as fixed dates, so the same query works on a different year.

**Channel, discount, weekend (`sql/03_channel_discount.sql`).** Channel performance counts distinct orders and sums net revenue per channel. Online: 249 orders, 406 lines, PKR 1,902,491, average order PKR 7,641. Store: 203 orders, 347 lines, PKR 2,560,396, average order PKR 12,613. The discount query compares average line amount for discounted lines against full-price lines, on the amount paid: PKR 3,542 against PKR 6,566. Returned lines are included in both averages, because the claim is about line value as sold. The weekend query uses SQLite `strftime('%w')`, where 0 is Sunday and 6 is Saturday. Weekdays carry 78.5% of net revenue, PKR 3,501,577, and weekends 21.5%, PKR 961,309. That share is not normalised per day. Five weekdays against two weekend days would give about 71% on its own, so 78.5% means weekdays are stronger per day as well, but the pack reports the share, not a per-day rate.

**Category mix (`sql/04_category_mix.sql`).** Net revenue and gross profit per month and category, kept lines only, with the sale-line count over all lines. The annual category table in `summary.json` is the same logic over the year. Electronics leads on money with PKR 1,879,092 from 113 lines. Groceries leads on lines with 291, but earns PKR 868,023. That contrast is claim C3.

**The ten claims and their true values (`sql/05_claims_truth.sql` plus Python).** Each claim has one definition of truth:

| Claim | Draft method | True value definition |
|---|---|---|
| C1 Revenue | List total, nothing subtracted | Net revenue, kept lines only |
| C2 H2 growth | Computed correctly | H2 against H1 net revenue, percent |
| C3 Top category | Most sale lines | Most net revenue |
| C4 Best month | Latest month assumed best | Highest monthly net revenue |
| C5 Biggest channel | Most orders | Most orders, with the revenue leader stated in the correction |
| C6 Discount effect | Overall average line value | Discounted-lines average, against full-price average |
| C7 Weekday share | Computed correctly | Weekday share of net revenue |
| C8 Returns rate | Computed correctly | Returns over gross sales, and below 5% |
| C9 Top margin | Computed correctly | Highest category gross margin, kept lines |
| C10 Repeat rate | Computed correctly | Repeat rate, first month against latest month |

**Verdict tolerances.** Text claims must match exactly. Numeric claims pass inside a tolerance: C1 and C6 within 0.5% of the true value, C2 within 0.1 percentage points, C7 and C10 within 0.5 points, C8 and C9 within 0.2 points. C8 must also be below 5%, because the claim says so. These tolerances forgive rounding in a draft. They do not forgive a wrong definition. The C1 error is PKR 220,596, about ten times its tolerance. The workbook repeats the same tolerances beside the verdict formulas, so the sheet and the register judge by the same rule.

**The cross-check.** Before any verdict, the SQL truth and the Python truth must agree for all ten claims. Numbers must agree within 0.5, money or percentage points. Text must match exactly. Two limits on this cross-check, stated plainly. For C9 the cross-check compares the winning category name, not the margin percent. For C10 it compares the latest month only, not the first month. The register values for those still come from the Python recompute, and the checks script recomputes them a third time.

**Workbook formulas.** The Claims Register verdict is a formula: exact match for text claims, absolute difference against tolerance for numeric claims. The Monthly totals row sums the 12 months. Margin and average order value in the totals row are formulas over those sums. Month-on-month growth is a formula per row. The live-checks block finds the best and weakest month revenue with MAXIFS and MINIFS over the month column, names the months with INDEX and MATCH, and totals net revenue with AGGREGATE as a second path beside SUM. The Category Mix shares are formulas, and its total is checked with AGGREGATE too. MAXIFS, MINIFS, and AGGREGATE are written with the `_xlfn.` prefix so LibreOffice recalculates them. The Cover numbers and the monthly and category values themselves are values from `summary.json`, not formulas. I state that split plainly: edit a monthly value and the totals, growth, and live checks move, but the Cover does not.

## 8. Outputs

Every output file, and what it shows:

| File | What it shows |
|---|---|
| `outputs/draft_claims.json` | The draft: 10 claims with draft values, labelled UNVERIFIED |
| `outputs/draft_claims.md` | The same draft in readable form, labelled UNVERIFIED |
| `outputs/claims_register.csv` | One row per claim: draft value, true value, verdict, correction |
| `outputs/claims_register.md` | The register in readable form: 6 PASS, 4 FAIL, with corrections |
| `outputs/summary.json` | Headline numbers, claims, monthly table, category table, channel and discount splits |
| `outputs/ai_assisted_analysis_SAMPLE.xlsx` | The deliverable workbook: 5 sheets, live verdict formulas |
| `outputs/ai_assisted_analysis_SAMPLE.pdf` | The deliverable report: 2 pages, headlines, register, monthly table, method |
| `outputs/monthly_revenue.png` | Net revenue by month, March highlighted as best |
| `outputs/category_mix.png` | Annual net-revenue share by category, donut chart |
| `outputs/claims_score.png` | Draft against true for C1 revenue and C6 discount average |
| `data/processed/jhelum.db` | The built database, 8 tables. Local-only, rebuilds from the scripts |

The monthly table, as validated:

| Month | Orders | Net revenue (PKR) | Margin | Returns rate | Repeat rate |
|---|---|---|---|---|---|
| January | 33 | 320,161 | 22.3% | 4.1% | 0.0% |
| February | 29 | 339,825 | 23.2% | 2.8% | 50.0% |
| March | 36 | 498,736 | 21.9% | 3.8% | 65.2% |
| April | 35 | 340,085 | 22.7% | 1.3% | 48.0% |
| May | 38 | 408,373 | 23.2% | 7.9% | 66.7% |
| June | 34 | 288,513 | 24.3% | 5.3% | 65.5% |
| July | 39 | 332,069 | 23.2% | 2.4% | 44.1% |
| August | 40 | 338,761 | 23.1% | 13.8% | 71.4% |
| September | 30 | 348,063 | 21.2% | 2.0% | 60.7% |
| October | 48 | 390,289 | 21.5% | 1.7% | 75.6% |
| November | 50 | 449,947 | 24.6% | 4.1% | 78.6% |
| December | 40 | 408,065 | 23.3% | 0.0% | 78.4% |
| **2026 total** | **452** | **4,462,886** | **22.9%** | **4.2%** | **—** |

The category table, as validated:

| Category | Lines | Net revenue (PKR) | Share | Margin |
|---|---|---|---|---|
| Electronics | 113 | 1,879,092 | 42.1% | 19.9% |
| Home & Kitchen | 141 | 1,088,945 | 24.4% | 27.6% |
| Groceries | 291 | 868,023 | 19.4% | 14.4% |
| Clothing | 116 | 475,168 | 10.6% | 35.8% |
| Beauty & Care | 92 | 151,658 | 3.4% | 33.8% |

One small correction to my own README, found while writing this document. The README table shows the Groceries share as 19.5%. The exact share is 19.4498%, which rounds to 19.4% at one decimal. The table above uses 19.4%. The README itself is untouched, as it should be in a documentation pass, and section 12 lists the point.

## 9. Data-quality checks

`src/checks.py` runs 216 checks. All 216 pass. I ran them on the delivered files, and again on a clean rebuild described in section 10. The checks recompute everything from the raw CSV files independently, in Python, without the pipeline code. Then they compare that recompute against the database, the register, the workbook, the PDF, and the README. A mistake in any one path shows up as a failure.

The 216 checks fall into eight groups:

- **Files exist, 34 checks.** Every expected file is present, including the built database, workbook, PDF, and charts. No database file sits in `outputs/`. If files are missing, the script lists them and stops with a clear message.
- **Raw files, 19 checks.** 753 lines, the 13 expected columns, all 12 months of 2026, 452 orders, 126 customers, only Store and Online channels, the 5 expected categories, discount values only 0, 5, and 10, 95 discounted lines, 32 returned lines, qty 1 to 4, line amount equals qty times price times one minus discount on every line, no empty cells, all dates in 2026, 12 prior-year rows, and the manifest agreeing with the file on lines, orders, seed, and scenario.
- **Money reconciliation, 7 checks.** List total PKR 4,683,482.00, discounts PKR 26,885.35, gross equals list minus discounts, net equals gross minus returns, list equals net plus discounts plus returns, net PKR 4,462,886.30, and the manifest totals matching the recompute.
- **Database, 39 checks.** Fact 753 rows, monthly KPI 12 rows, category-monthly 60 rows, 25 products, 126 customers. Monthly KPI sums match the CSV recompute for net, list, discounts, and returns. Every month's net revenue and order count match an independent Python recompute, 24 checks. Best month is March. H2 beats H1 by 3.26%. Online has more orders, the Store has more revenue, and discounted lines average less than full-price lines.
- **Claims, 50 checks.** The register has 10 rows, 6 PASS and 4 FAIL, and the failures are exactly C1, C3, C4, and C6. The draft is labelled UNVERIFIED. For each claim: the register draft value matches the draft file, the true value matches a third independent recompute in the checks script, the verdict is the expected one, and the correction text is non-empty. Then the planted mistakes themselves are pinned: the C1 draft quoted the list total, the C3 draft named Groceries while Electronics leads on money, the C4 draft named December while March is best, the C6 draft quoted the overall average, and Clothing is the highest-margin category.
- **Workbook, 31 checks.** The workbook is recalculated in LibreOffice, headless, and the recalculated values are read back. Five sheets in the right order. The Cover headline labels are all present. Zero error values anywhere. All 10 verdict formulas recalculate to the register verdicts. PASS count 6, FAIL count 4. Monthly totals: net PKR 4,462,886, orders 452, margin 22.85%. MAXIFS best month March PKR 498,736, MINIFS weakest month June PKR 288,513, AGGREGATE total equals SUM total, and the check cell says OK. Category Mix total equals net revenue, shares sum to 100%, AGGREGATE total matches, and Electronics is the top row.
- **Report PDF, 11 checks.** Exactly 2 pages, larger than 20 KB, and the text contains the key figures, including both the draft's PKR 4,683,482 and the true PKR 4,462,886 side by side.
- **Docs and regression, 25 checks.** The README, package note, and data README contain the verified figures and terms. The draft markdown is labelled UNVERIFIED. Requirements pin matplotlib 3.8.4. The licence is proprietary. Summary totals match the recompute. The builder scripts contain no sample category or channel names and no hardcoded sample shape, so renamed groups in client data do not silently drop. August returns are 6 lines, none Electronics, worth PKR 54,406, and the READMEs describe them truly. The loader guards its inputs before deleting the database.

The checks need the built files in place, plus LibreOffice and the poppler tools for the recalc and PDF checks. Without those tools the affected checks fail or stop with an error. They do not skip quietly. On a fresh clone, build first (section 10), then check.

I also recomputed the headlines myself, outside the project's code, straight from the raw CSV: 753 lines, 452 orders, 126 customers, 25 products, list PKR 4,683,482.00, discounts PKR 26,885.35, gross PKR 4,656,596.65, returns PKR 193,710.35, net PKR 4,462,886.30, profit PKR 1,019,717.36, margin 22.85%, returns rate 4.16%, average order PKR 9,873.64. Every figure matched.

## 10. How to run

From a fresh clone, five steps. Python 3.12. No API key and no network access are needed at any step. The draft step runs the included script offline. It does not call a live AI service.

1. Install the pinned packages: `pip install -r requirements.txt`
2. Build the database from the committed sample files: `python3 src/load_data.py`
3. Draft, then validate: `python3 src/draft_claims.py` then `python3 src/validate_claims.py` — expect 10 claims drafted, then 6 PASS and 4 FAIL.
4. Build the deliverables: `python3 src/build_charts.py`, `python3 src/build_workbook.py`, then `python3 src/build_report.py`
5. Verify everything: `python3 src/checks.py` — expect 216 of 216 checks passing. This step needs LibreOffice and poppler (`pdfinfo`, `pdftotext`) on the machine.

Those steps run offline from the committed raw files. I verified them that way: I copied the project without the database, workbook, PDF, and charts, ran the generator and then steps 2 to 5 in order, and got 216 of 216 checks passing. The regenerated raw files and text outputs were byte-identical to the delivered ones. The rebuilt workbook and PDF matched the delivered sizes, and the checks prove their contents agree.

One warning about the generator. `python3 src/generate_data.py` rewrites the raw files with the sample data. That is correct for reproducing this sample. On a real client folder it would overwrite the client's export. For client work, never run the generator. Put the client's daily sales export in place of `data/raw/daily_sales.csv`, with the same column names, and run from step 2. The draft, register, workbook, and PDF rebuild from the new lines. The claims that fail will be different, because they depend on that client's data. That is exactly why the validation step exists and is never skipped.

Two more reuse notes, stated plainly. First, the checks pin this sample's numbers: 753 lines, 452 orders, the March best month, the exact money totals. A client file will build, draft, validate, and report correctly, but the pinned checks will fail until their expected values are updated. They are a regression guard for this delivery, not a general validator. Second, if the client's own AI tool supplies the draft instead of the included script, the draft must be put into the `draft_claims.json` shape first: the same ten claim IDs, kinds, and units. The validator checks those ten claims. It does not parse free-text analysis.

## 11. Results

The headline numbers, SAMPLE data, Jhelum Store, Jan–Dec 2026:

- **Net revenue PKR 4,462,886. List total PKR 4,683,482. Discounts PKR 26,885. Returns PKR 193,710, which is 4.16% of gross sales.**
- **452 orders, 753 sale lines, 126 customers, 25 products. Average order value PKR 9,873.64.**
- **Gross profit PKR 1,019,717. Gross margin 22.85%.**
- **Best month March, PKR 498,736. Weakest month June, PKR 288,513. A swing of PKR 210,223.**
- **Second half beat first half by 3.26%: PKR 2,267,194 against PKR 2,195,693.**
- **Draft claims validated: 6 PASS, 4 FAIL. 216 of 216 checks passing.**

The claims register, draft against true:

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

- **C1, revenue overstated by PKR 220,596.** The draft quoted the list total and never subtracted discounts or returns. A manager budgeting on the draft number would plan on money the shop never kept.
- **C3, wrong top category.** Groceries has the most sale lines, 291 of 753. Electronics earns the most money, PKR 1,879,092 against Groceries at PKR 868,023. Lines are not money. Stocking decisions follow revenue, not line count.
- **C4, wrong best month.** December is strong, not best. March beats it by PKR 90,671. The draft assumed the latest month was the best. Recency bias, stated as fact.
- **C6, discounts do not lift basket value here.** Discounted lines average PKR 3,542, less than full-price lines at PKR 6,566. Most discounted lines are cheap Groceries lines, 76 of 95, so they pull the average down. The draft quoted the overall average, PKR 6,184, as if it were the discounted average.

What the draft got right matters too. H2 did beat H1. Returns are under control at 4.2%. Clothing really is the highest-margin category at 35.8%. Weekdays really do carry 78.5% of revenue. The repeat rate really did climb from 0% in January to 78.4% in December. And C5 is the subtle one. Online is the biggest channel by orders, 249 against 203, so the claim passes. On money the Store leads, PKR 2,560,396 against PKR 1,902,491. The register marks C5 PASS with that correction attached, because "biggest" depends on the question asked. Growing Online means growing its basket, not just its order count.

The evidence behind every number is the same chain: raw CSV, staging, star schema, monthly KPI table, draft, register, workbook formulas, report. The counts reconcile at 753 lines through every layer. Net revenue is PKR 4,462,886 in the raw file, the database, the register, the workbook totals, and the PDF. The checks in section 9 prove each link.

## 12. Limitations & honest notes

What this project does not do, stated plainly:

- **The shop is a sample.** Jhelum Store, the customers, the products, and the 753 sale lines are synthetic, generated with seed 31. The numbers prove the method. They say nothing about any real business.
- **The draft is a script, not a live AI service.** `src/draft_claims.py` plays the role of the AI assistant. No API key, no network call, and no live model are involved. The four mistakes are planted by design, one per failure type. A real draft from a client's AI tool will make different mistakes, in different claims. That is the reason the validation step is never skipped, and it is also why this sample cannot prove how often a real draft fails. It proves the checking machinery, not the failure rate.
- **Ten fixed claims.** The validator checks the same ten claim topics every run. It does not parse free-text analysis, and it cannot check a claim it has no definition for. A client draft with different claims needs new truth queries and new verdict rules. The package note says a client's own AI tool can supply the draft. That is true only after the draft is put into the `draft_claims.json` shape with the same ten claim IDs.
- **Verdict tolerances forgive rounding, by design.** C1 passes within 0.5% of true net revenue, about PKR 22,314 on this sample. A draft that is wrong by less than the tolerance passes. The tolerances are printed in the workbook so the client can see the bar each claim had to clear.
- **C5 passes on a narrow definition.** "Biggest channel" is judged on orders. On revenue the Store leads. The correction says so, but the verdict word is PASS. A reader who reads only the verdict column will miss the channel story. Read the corrections.
- **The cross-check has two soft spots.** For C9 it compares the winning category, not the margin percent. For C10 it compares the latest month, not the first. The values are still recomputed independently in the checks script, but the SQL-against-Python agreement inside the validator does not cover those two figures.
- **Correction text assumes the sample pattern in places.** Most corrections are built from the computed numbers and adapt to new data. The C8 correction always says returns are below 5%, because the claim says so. On data where returns run above 5%, the verdict would fail correctly but the correction sentence would read wrong. The same care applies to any client run: read the register before sending it.
- **One year, one shop, no costs beyond unit cost.** Gross profit uses unit cost only. Rent, wages, delivery, payment fees, and return-handling costs are not in the data, so margin here is gross margin, not profit. Returned lines are treated as earning nothing and costing nothing. A real return costs handling time and sometimes the goods.
- **January repeat rate is an artefact.** It is 0% because January is the first month in the file. Customers who bought before 2026 are invisible. The climb to 78.4% is real inside the data, but the starting point says more about the file than the shop.
- **Discount and weekday findings are descriptive, not causal.** Discounted lines average less because discounts sit on cheap Groceries lines. The pack does not prove discounts cause smaller baskets, and it runs no test that could. Weekday share is not normalised per day. Both findings describe this year. Neither is a controlled experiment.
- **Reuse needs care.** The generator overwrites the raw files, so it must never run on a client folder. The loader expects the same column names as the sample. A product name appearing in two categories would break the product dimension's unique name. The report and workbook titles name Jhelum Store and 2026 directly, and the report is built to be exactly 2 pages for 12 months and 10 claims. A different shop name, year, or month count needs those lines updated. The checks pin the sample numbers and will fail on client data until updated.
- **Schema enforcement is weaker than it looks.** Foreign keys are declared but not switched on in the loader. The monthly KPI and category tables are built with `CREATE TABLE AS SELECT` and carry no keys. The checks prove the grain and the totals. The database alone does not enforce them.
- **Workbook values are mostly values.** Only the verdicts, counts, totals, growth, shares, and live-checks block are formulas. The Cover numbers and the monthly and category values come from `summary.json`. Editing a monthly value does not update the Cover. Formula ranges are fixed at build time for 12 months, 10 claims, and 5 categories.
- **Checks need the built files and two tools.** The database, workbook, PDF, and charts must exist before `src/checks.py` can pass, and LibreOffice plus poppler must be installed for the recalc and PDF checks. The chart checks prove the files exist. They do not read the chart contents. Two PDF text checks search for the single characters "6" and "4", which proves very little on its own. The stronger PDF checks search for the full revenue figures.
- **One README rounding slip.** The README category table shows Groceries at 19.5% of revenue. The exact share is 19.4498%, which rounds to 19.4%. Section 8 uses the correct figure. The README is unchanged in this documentation pass.
- **Pinned packages.** `requirements.txt` pins exact versions, including matplotlib 3.8.4, the oldest 3.x release with a Python 3.12 wheel. The pin is deliberate and the file says why.

None of these limits break the core promise. The client gets the fast draft, every claim re-checked twice against their own data, the true numbers with plain-English corrections, and proof that the totals agree from the raw file to the workbook. The limits mark where this project ends and a bigger engagement would begin.

## 13. File structure

The repo on GitHub holds 35 files, including this document. One more file exists in my local copy only: the database. It is excluded by the `.gitignore` because the scripts rebuild it. I mark it local-only below so the list is honest about both places.

```text
p31-ai-assisted-data-analysis-pack/
├── README.md                  Project summary, headline numbers,
│                              claims table, reproduce steps
├── DOCUMENTATION.md           This document
├── PACKAGE-NOTE.md            Service tiers and what is not included
├── LICENSE                    Licence file, all rights reserved
├── requirements.txt           openpyxl, reportlab, matplotlib, pinned
├── .gitignore                 Database and recalc-copy rules
├── data/
│   ├── README.md              Data dictionary and the plan
│   ├── schema.sql             Staging tables and star schema
│   ├── raw/
│   │   ├── daily_sales.csv    753 SAMPLE sale lines, Jan–Dec 2026
│   │   ├── monthly_prior_year.csv
│   │   │                      12 rows of 2025 monthly totals
│   │   └── data_manifest.json Seed, monthly plan, verified totals
│   └── processed/
│       └── jhelum.db          SQLite database, 8 tables
│                              (local-only, rebuildable)
├── outputs/
│   ├── draft_claims.json      The draft: 10 claims, UNVERIFIED
│   ├── draft_claims.md        The draft in readable form
│   ├── claims_register.csv    Register: draft, true, verdict,
│   │                          correction, one row per claim
│   ├── claims_register.md     The register in readable form
│   ├── summary.json           Headline numbers, machine-readable
│   ├── ai_assisted_analysis_SAMPLE.xlsx
│   │                          The deliverable: 5-sheet workbook
│   │                          with live verdict formulas
│   ├── ai_assisted_analysis_SAMPLE.pdf
│   │                          The deliverable: 2-page report
│   ├── monthly_revenue.png    Net revenue by month chart
│   ├── category_mix.png       Category share donut chart
│   └── claims_score.png       Draft against true chart, C1 and C6
├── sql/
│   ├── 01_monthly_kpi.sql     The KPI table, one row per month
│   ├── 02_growth.sql          Month-on-month, year-on-year,
│   │                          half-year comparison
│   ├── 03_channel_discount.sql
│   │                          Channel, discount, weekend queries
│   ├── 04_category_mix.sql    Category mix by month, 60 rows
│   └── 05_claims_truth.sql    True value of every claim, from
│                              the database
└── src/
    ├── generate_data.py       Generates the SAMPLE files, seed 31
    ├── load_data.py           Loads staging, builds star schema
    │                          and KPI tables
    ├── draft_claims.py        Writes the 10-claim draft,
    │                          UNVERIFIED, offline
    ├── validate_claims.py     Validates every claim twice,
    │                          writes register and summary
    ├── build_charts.py        Builds the 3 charts
    ├── build_workbook.py      Builds the 5-sheet workbook
    ├── build_report.py        Builds the 2-page report PDF
    └── checks.py              216 checks over data, database,
                               register, workbook recalc, PDF,
                               README
```

How the files connect, in one line each:

- `generate_data.py` writes the raw files. Nothing else writes raw data. Never run it on a client folder.
- `load_data.py` reads the raw files, `data/schema.sql`, and two SQL files, and writes the database.
- `draft_claims.py` reads the database and writes the draft. It makes no network call.
- `validate_claims.py` reads the draft, the raw files, the database, and `sql/05_claims_truth.sql`, and writes the register and `summary.json`.
- `build_charts.py`, `build_workbook.py`, and `build_report.py` read `summary.json` and write the charts, workbook, and PDF.
- `checks.py` reads everything and writes nothing that lasts. It is the referee for the other seven scripts.
- `README.md` is the short version of this document. I left it untouched when adding this file.

That is the whole project. A fast draft with its errors left in plain sight, every claim recomputed twice from the data, and a register that shows exactly which numbers a manager can act on.

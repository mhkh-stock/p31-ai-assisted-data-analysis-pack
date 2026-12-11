"""P31 — verification suite: proves the pack, never trusts it.

Recomputes everything independently — from the raw CSVs in Python,
not from the database — and compares it with the database, the
claims register, the workbook (recalculated in LibreOffice), the
report PDF and the README. A mistake in any one shows up as a
failure. Includes an independent re-implementation of every claim's
true value that must reproduce the register row for row, and a
LibreOffice recalc of the workbook's live formulas (MAXIFS / MINIFS /
AGGREGATE are written with the _xlfn. prefix so LibreOffice
recalculates them).

Usage:  python3 src/checks.py   (exit 0 = all passing)
"""
import csv
import json
import shutil
import sqlite3
import subprocess
import sys
from datetime import date
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "jhelum.db"
XLSX = ROOT / "outputs" / "ai_assisted_analysis_SAMPLE.xlsx"
PDF = ROOT / "outputs" / "ai_assisted_analysis_SAMPLE.pdf"
SUMMARY = ROOT / "outputs" / "summary.json"
REGISTER = ROOT / "outputs" / "claims_register.csv"

CHECKS = 0
FAILURES = []


def check(name, ok, detail=""):
    global CHECKS
    CHECKS += 1
    if not ok:
        FAILURES.append(f"{name}  ({detail})")
    print(f"{'PASS' if ok else 'FAIL'}  {name}"
          + (f"  ({detail})" if detail and not ok else ""))


def close(a, b, tol=0.01):
    return a is not None and b is not None and abs(a - b) <= tol


def read_csv(name):
    with open(ROOT / "data" / "raw" / name, newline="") as f:
        return list(csv.DictReader(f))


def main():
    # ================= 1. Files exist =================
    expected = [
        "README.md", "PACKAGE-NOTE.md", "requirements.txt", ".gitignore",
        "LICENSE",
        "data/README.md", "data/schema.sql",
        "data/raw/daily_sales.csv", "data/raw/monthly_prior_year.csv",
        "data/raw/data_manifest.json",
        "data/processed/jhelum.db",
        "sql/01_monthly_kpi.sql", "sql/02_growth.sql",
        "sql/03_channel_discount.sql", "sql/04_category_mix.sql",
        "sql/05_claims_truth.sql",
        "src/generate_data.py", "src/load_data.py",
        "src/draft_claims.py", "src/validate_claims.py",
        "src/build_charts.py", "src/build_workbook.py",
        "src/build_report.py", "src/checks.py",
        "outputs/summary.json", "outputs/draft_claims.json",
        "outputs/draft_claims.md", "outputs/claims_register.csv",
        "outputs/claims_register.md",
        "outputs/ai_assisted_analysis_SAMPLE.xlsx",
        "outputs/ai_assisted_analysis_SAMPLE.pdf",
        "outputs/monthly_revenue.png", "outputs/category_mix.png",
        "outputs/claims_score.png",
    ]
    for f in expected:
        check(f"file exists: {f}", (ROOT / f).exists())
    check("no .db file in outputs (db stays local, never uploaded)",
          not list((ROOT / "outputs").glob("*.db")))
    missing = [f for f in expected if not (ROOT / f).exists()]
    if missing:
        print(f"\n{CHECKS} checks, {len(FAILURES)} failures")
        print("FAILURES:")
        for f in FAILURES:
            print("  -", f)
        print("Cannot continue: missing file(s) above — rebuild first "
              "(see README Reproduce).")
        sys.exit(1)

    # ================= 2. Raw CSVs =================
    sales = read_csv("daily_sales.csv")
    prior = read_csv("monthly_prior_year.csv")
    manifest = json.loads((ROOT / "data" / "raw" / "data_manifest.json").read_text())

    check("daily_sales: 753 lines", len(sales) == 753, f"got {len(sales)}")
    check("daily_sales: header is the 13 expected columns",
          list(sales[0]) == ["order_id", "sale_date", "customer_id",
                             "customer_type", "channel", "product",
                             "category", "qty", "unit_price_pkr",
                             "unit_cost_pkr", "discount_pct",
                             "line_amount_pkr", "returned"])
    months = sorted({r["sale_date"][:7] for r in sales})
    check("daily_sales: all 12 months of 2026 present",
          months == [f"2026-{m:02d}" for m in range(1, 13)],
          f"got {months}")
    check("daily_sales: 452 orders",
          len({r["order_id"] for r in sales}) == 452,
          f"got {len({r['order_id'] for r in sales})}")
    check("daily_sales: 126 customers",
          len({r["customer_id"] for r in sales}) == 126)
    check("daily_sales: channels are only Store / Online",
          {r["channel"] for r in sales} == {"Store", "Online"})
    check("daily_sales: categories are the 5 expected",
          {r["category"] for r in sales} == {"Groceries", "Electronics",
                                             "Home & Kitchen", "Clothing",
                                             "Beauty & Care"})
    check("daily_sales: discount_pct is only 0, 5 or 10",
          {r["discount_pct"] for r in sales} <= {"0", "5", "10"})
    check("daily_sales: 95 discounted lines",
          sum(1 for r in sales if r["discount_pct"] != "0") == 95)
    check("daily_sales: 32 returned lines",
          sum(1 for r in sales if r["returned"] == "1") == 32)
    check("daily_sales: qty is 1-4 on every line",
          all(1 <= int(r["qty"]) <= 4 for r in sales))
    bad_amount = [r for r in sales
                  if abs(float(r["line_amount_pkr"])
                         - int(r["qty"]) * float(r["unit_price_pkr"])
                         * (1 - float(r["discount_pct"]) / 100)) > 0.01]
    check("daily_sales: line_amount = qty x price x (1 - discount) on all lines",
          not bad_amount, f"{len(bad_amount)} bad")
    check("daily_sales: no empty cells anywhere",
          all(v != "" for r in sales for v in r.values()))
    check("daily_sales: dates are all in 2026",
          all(r["sale_date"].startswith("2026-") for r in sales))
    check("monthly_prior_year: 12 rows, 2025 months",
          len(prior) == 12 and
          sorted(r["month"] for r in prior) == [f"2025-{m:02d}" for m in range(1, 13)])
    check("manifest: sale_lines matches the CSV",
          manifest["totals"]["sale_lines"] == len(sales))
    check("manifest: orders matches the CSV",
          manifest["totals"]["orders"] == len({r["order_id"] for r in sales}))
    check("manifest: seed is 31", manifest["seed"] == 31)
    check("manifest: scenario names Jhelum Store",
          "Jhelum Store" in manifest["scenario"])

    # ================= 3. Money reconciliation (from the CSVs) ====
    list_total = sum(int(r["qty"]) * float(r["unit_price_pkr"]) for r in sales)
    discounts = sum(int(r["qty"]) * float(r["unit_price_pkr"])
                    * float(r["discount_pct"]) / 100 for r in sales)
    gross = sum(float(r["line_amount_pkr"]) for r in sales)
    ret = sum(float(r["line_amount_pkr"]) for r in sales if r["returned"] == "1")
    net = gross - ret
    check("money: list total = PKR 4,683,482.00",
          close(list_total, 4683482.00), f"got {list_total:,.2f}")
    check("money: discounts = PKR 26,885.35",
          close(discounts, 26885.35), f"got {discounts:,.2f}")
    check("money: gross = list - discounts",
          close(gross, list_total - discounts), f"{gross:,.2f}")
    check("money: net = gross - returns",
          close(net, gross - ret), f"{net:,.2f}")
    check("money: list = net + discounts + returns",
          close(list_total, net + discounts + ret))
    check("money: net = PKR 4,462,886.30",
          close(net, 4462886.30), f"got {net:,.2f}")
    check("money: manifest totals match the recompute",
          close(manifest["totals"]["list_total_pkr"], list_total)
          and close(manifest["totals"]["discounts_pkr"], discounts)
          and close(manifest["totals"]["gross_sales_pkr"], gross)
          and close(manifest["totals"]["returns_pkr"], ret)
          and close(manifest["totals"]["net_revenue_pkr"], net))

    # ================= 4. Database =================
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    n_fact = conn.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0]
    check("db: fact_sales has 753 rows", n_fact == 753, f"got {n_fact}")
    n_kpi = conn.execute("SELECT COUNT(*) FROM monthly_kpi").fetchone()[0]
    check("db: monthly_kpi has 12 rows", n_kpi == 12, f"got {n_kpi}")
    n_cat = conn.execute("SELECT COUNT(*) FROM category_monthly").fetchone()[0]
    check("db: category_monthly has 60 rows (12 x 5)", n_cat == 60, f"got {n_cat}")
    n_prod = conn.execute("SELECT COUNT(*) FROM dim_product").fetchone()[0]
    check("db: dim_product has 25 products", n_prod == 25, f"got {n_prod}")
    n_cust = conn.execute("SELECT COUNT(*) FROM dim_customer").fetchone()[0]
    check("db: dim_customer has 126 customers", n_cust == 126, f"got {n_cust}")
    db_net = conn.execute(
        "SELECT SUM(net_revenue_pkr) FROM monthly_kpi").fetchone()[0]
    check("db: monthly_kpi net sums to the CSV net",
          close(db_net, net), f"got {db_net:,.2f}")
    db_list = conn.execute("SELECT SUM(list_total_pkr) FROM monthly_kpi").fetchone()[0]
    check("db: monthly_kpi list total matches the CSV list total",
          close(db_list, list_total))
    db_disc = conn.execute("SELECT SUM(discounts_pkr) FROM monthly_kpi").fetchone()[0]
    check("db: monthly_kpi discounts match the CSV discounts",
          close(db_disc, discounts))
    db_ret = conn.execute("SELECT SUM(returns_pkr) FROM monthly_kpi").fetchone()[0]
    check("db: monthly_kpi returns match the CSV returns",
          close(db_ret, ret))
    # monthly_kpi row-for-row vs an independent Python recompute
    kept = [r for r in sales if r["returned"] == "0"]
    for row in conn.execute("SELECT * FROM monthly_kpi ORDER BY month"):
        mon = row["month"]
        m_rows = [r for r in kept if r["sale_date"][:7] == mon]
        m_all = [r for r in sales if r["sale_date"][:7] == mon]
        exp_net = sum(float(r["line_amount_pkr"]) for r in m_rows)
        exp_orders = len({r["order_id"] for r in m_all})
        check(f"db: {mon} net revenue matches the CSV recompute",
              close(row["net_revenue_pkr"], exp_net),
              f"db {row['net_revenue_pkr']:,.2f} vs csv {exp_net:,.2f}")
        check(f"db: {mon} orders match the CSV recompute",
              row["orders"] == exp_orders,
              f"db {row['orders']} vs csv {exp_orders}")
    # sql/02 growth: H2 > H1, March best
    best = conn.execute("SELECT month FROM monthly_kpi ORDER BY "
                        "net_revenue_pkr DESC LIMIT 1").fetchone()[0]
    check("db: best month is 2026-03", best == "2026-03", f"got {best}")
    h1 = conn.execute("SELECT SUM(net_revenue_pkr) FROM monthly_kpi "
                      "WHERE month <= '2026-06'").fetchone()[0]
    h2 = conn.execute("SELECT SUM(net_revenue_pkr) FROM monthly_kpi "
                      "WHERE month > '2026-06'").fetchone()[0]
    check("db: H2 net revenue beats H1",
          h2 > h1, f"H1 {h1:,.0f} H2 {h2:,.0f}")
    check("db: H2 vs H1 growth is +3.3%",
          close(100.0 * (h2 - h1) / h1, 3.26, 0.05),
          f"got {100.0 * (h2 - h1) / h1:.2f}%")
    # sql/03 channel + discount truths
    ch = {r["channel"]: dict(r) for r in conn.execute(
        """SELECT channel, COUNT(DISTINCT order_id) AS orders,
                  SUM(CASE WHEN returned = 0 THEN line_amount_pkr ELSE 0 END)
                      AS net_revenue_pkr FROM fact_sales GROUP BY channel""")}
    check("db: Online has more orders than the Store",
          ch["Online"]["orders"] > ch["Store"]["orders"],
          f"Online {ch['Online']['orders']} Store {ch['Store']['orders']}")
    check("db: Store has more net revenue than Online",
          ch["Store"]["net_revenue_pkr"] > ch["Online"]["net_revenue_pkr"])
    disc_avg = conn.execute(
        "SELECT AVG(line_amount_pkr) FROM fact_sales WHERE discount_pct > 0"
        ).fetchone()[0]
    full_avg = conn.execute(
        "SELECT AVG(line_amount_pkr) FROM fact_sales WHERE discount_pct = 0"
        ).fetchone()[0]
    check("db: discounted lines average less than full-price lines",
          disc_avg < full_avg, f"disc {disc_avg:,.0f} full {full_avg:,.0f}")
    conn.close()

    # ================= 5. Claims: independent recompute =========
    summary = json.loads(SUMMARY.read_text())
    draft = json.loads((ROOT / "outputs" / "draft_claims.json").read_text())
    with open(REGISTER, newline="") as f:
        register = list(csv.DictReader(f))
    check("claims: register has 10 rows", len(register) == 10,
          f"got {len(register)}")
    check("claims: 6 PASS / 4 FAIL",
          sum(1 for r in register if r["verdict"] == "PASS") == 6
          and sum(1 for r in register if r["verdict"] == "FAIL") == 4,
          f"got {sum(1 for r in register if r['verdict'] == 'PASS')} PASS")
    check("claims: the 4 FAILs are C1, C3, C4, C6",
          [r["claim_id"] for r in register if r["verdict"] == "FAIL"]
          == ["C1", "C3", "C4", "C6"])
    check("claims: draft file is labelled UNVERIFIED",
          "UNVERIFIED" in draft["status"])
    check("claims: summary pass/fail matches the register",
          summary["claims_pass"] == 6 and summary["claims_fail"] == 4)

    # independent truth from the CSVs (same definitions as validate)
    by_rev, by_lines, by_month = {}, {}, {}
    for r in sales:
        by_lines[r["category"]] = by_lines.get(r["category"], 0) + 1
    for r in kept:
        by_rev[r["category"]] = by_rev.get(r["category"], 0) + float(r["line_amount_pkr"])
        by_month[r["sale_date"][:7]] = by_month.get(r["sale_date"][:7], 0) + float(r["line_amount_pkr"])
    top_rev = max(by_rev, key=by_rev.get)
    top_lines = max(by_lines, key=by_lines.get)
    best_month = max(by_month, key=by_month.get)
    disc_rows = [float(r["line_amount_pkr"]) for r in sales if r["discount_pct"] != "0"]
    full_rows = [float(r["line_amount_pkr"]) for r in sales if r["discount_pct"] == "0"]
    disc_avg_csv = sum(disc_rows) / len(disc_rows)
    overall_avg = sum(float(r["line_amount_pkr"]) for r in sales) / len(sales)
    wd = sum(float(r["line_amount_pkr"]) for r in kept
             if date.fromisoformat(r["sale_date"]).weekday() < 5)
    weekday_share = 100.0 * wd / net
    returns_rate = 100.0 * ret / gross
    margins = {}
    for r in kept:
        v, p = margins.get(r["category"], (0.0, 0.0))
        margins[r["category"]] = (
            v + float(r["line_amount_pkr"]),
            p + float(r["line_amount_pkr"]) - int(r["qty"]) * float(r["unit_cost_pkr"]))
    margins = {c: 100.0 * p / v for c, (v, p) in margins.items()}
    top_margin = max(margins, key=margins.get)
    first = {}
    for r in sorted(sales, key=lambda x: x["sale_date"]):
        first.setdefault(r["customer_id"], r["sale_date"][:7])
    dec_custs = {r["customer_id"] for r in sales if r["sale_date"][:7] == "2026-12"}
    dec_new = sum(1 for c in dec_custs if first[c] == "2026-12")
    rep_dec = 100.0 * (len(dec_custs) - dec_new) / len(dec_custs)

    truth = {
        "C1": net, "C2": 100.0 * (h2 - h1) / h1, "C3": top_rev,
        "C4": best_month, "C5": "Online", "C6": disc_avg_csv,
        "C7": weekday_share, "C8": returns_rate,
        "C9": margins[top_margin], "C10": rep_dec,
    }
    tol = {"C1": max(1.0, 0.005 * net), "C2": 0.1, "C6": max(1.0, 0.005 * disc_avg_csv),
           "C7": 0.5, "C8": 0.2, "C9": 0.2, "C10": 0.5}
    for row in register:
        cid = row["claim_id"]
        draft_row = next(c for c in draft["claims"] if c["id"] == cid)
        check(f"claims {cid}: register draft value matches draft_claims.json",
              str(draft_row["draft_value"]) == row["draft_value"]
              or close(float(draft_row["draft_value"]), float(row["draft_value"])),
              f"draft {draft_row['draft_value']} vs register {row['draft_value']}")
        if isinstance(truth[cid], str):
            ok = row["true_value"] == truth[cid]
            check(f"claims {cid}: true value is {truth[cid]} (independent recompute)",
                  ok, f"register says {row['true_value']}")
            exp_verdict = "PASS" if draft_row["draft_value"] == truth[cid] else "FAIL"
        else:
            ok = close(float(row["true_value"]), truth[cid], tol[cid])
            check(f"claims {cid}: true value matches the independent recompute",
                  ok, f"register {row['true_value']} vs recompute {truth[cid]:,.2f}")
            exp_verdict = ("PASS" if abs(draft_row["draft_value"] - truth[cid]) <= tol[cid]
                           else "FAIL")
        check(f"claims {cid}: verdict is {exp_verdict}",
              row["verdict"] == exp_verdict,
              f"register says {row['verdict']}")
        check(f"claims {cid}: correction text is non-empty",
              len(row["correction"]) > 20)
    # planted-mistake specifics
    check("claims C1: draft quoted the list total, not net",
          close(float(next(c for c in draft["claims"] if c["id"] == "C1")["draft_value"]),
                list_total))
    check("claims C3: draft named the top-by-lines category (Groceries)",
          next(c for c in draft["claims"] if c["id"] == "C3")["draft_value"] == "Groceries"
          and top_lines == "Groceries" and top_rev == "Electronics")
    check("claims C4: draft named December, true best is March",
          next(c for c in draft["claims"] if c["id"] == "C4")["draft_value"] == "2026-12"
          and best_month == "2026-03")
    check("claims C6: draft quoted the overall average as the discounted average",
          close(float(next(c for c in draft["claims"] if c["id"] == "C6")["draft_value"]),
                overall_avg, 0.01))
    check("claims C9: highest-margin category is Clothing",
          top_margin == "Clothing")

    # ================= 6. Workbook: LibreOffice recalc ==========
    recalc_dir = ROOT / "outputs" / ".recalc"
    if recalc_dir.exists():
        shutil.rmtree(recalc_dir)
    recalc_dir.mkdir(parents=True)
    res = subprocess.run(
        ["soffice", "--headless", "--convert-to", "xlsx",
         "--outdir", str(recalc_dir), str(XLSX)],
        capture_output=True, text=True, timeout=180)
    check("workbook: LibreOffice recalc ran",
          res.returncode == 0, res.stderr.strip()[-200:])
    recalc_xlsx = recalc_dir / XLSX.name
    check("workbook: recalculated file exists", recalc_xlsx.exists())
    wb = load_workbook(recalc_xlsx, data_only=True)
    check("workbook: 5 sheets", wb.sheetnames == ["Cover", "Claims Register",
          "Monthly", "Category Mix", "Data Dictionary"],
          f"got {wb.sheetnames}")
    # Cover headline labels: a vertical merge over A7:A16 once discarded
    # every label except "Net revenue" (openpyxl keeps only the top-left
    # cell) — the numbers in column B were left with no labels.
    wb0 = load_workbook(XLSX)
    cov = wb0["Cover"]
    labels = [cov.cell(row=r, column=1).value for r in range(7, 17)]
    check("workbook: Cover headline labels A7:A16 all present",
          labels == ["Net revenue", "List total (what the draft quoted)",
                     "Discounts given", "Returns", "Gross profit / margin",
                     "Orders / sale lines / customers", "Average order value",
                     "Best month", "H2 vs H1 revenue growth",
                     "AI claims validated"],
          f"got {labels}")
    # no error values anywhere
    errors = []
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and cell.value.startswith("#"):
                    errors.append(f"{ws.title}!{cell.coordinate}={cell.value}")
    check("workbook: zero error values after recalc", not errors,
          "; ".join(errors[:5]))
    reg = wb["Claims Register"]
    for i, row in enumerate(register, start=2):
        v = reg.cell(row=i, column=6).value
        check(f"workbook: verdict formula for {row['claim_id']} recalculates "
              f"to {row['verdict']}", v == row["verdict"], f"got {v!r}")
    check("workbook: PASS count formula = 6",
          reg.cell(row=12, column=6).value == 6,
          f"got {reg.cell(row=12, column=6).value!r}")
    check("workbook: FAIL count formula = 4",
          reg.cell(row=13, column=6).value == 4,
          f"got {reg.cell(row=13, column=6).value!r}")
    mon = wb["Monthly"]
    check("workbook: Monthly total net revenue = PKR 4,462,886",
          close(mon.cell(row=14, column=3).value, net),
          f"got {mon.cell(row=14, column=3).value}")
    check("workbook: Monthly total orders = 452",
          mon.cell(row=14, column=2).value == 452,
          f"got {mon.cell(row=14, column=2).value}")
    check("workbook: MAXIFS best-month revenue = March PKR 498,736",
          close(mon.cell(row=17, column=3).value, 498735.85, 0.5),
          f"got {mon.cell(row=17, column=3).value}")
    check("workbook: best month name = 2026-03",
          mon.cell(row=18, column=3).value == "2026-03",
          f"got {mon.cell(row=18, column=3).value!r}")
    check("workbook: MINIFS weakest-month revenue = June",
          close(mon.cell(row=19, column=3).value, 288513.25, 0.5),
          f"got {mon.cell(row=19, column=3).value}")
    check("workbook: weakest month name = 2026-06",
          mon.cell(row=20, column=3).value == "2026-06",
          f"got {mon.cell(row=20, column=3).value!r}")
    check("workbook: AGGREGATE total = SUM total",
          close(mon.cell(row=21, column=3).value, net),
          f"got {mon.cell(row=21, column=3).value}")
    check("workbook: AGGREGATE average monthly net is correct",
          close(mon.cell(row=22, column=3).value, net / 12, 0.5),
          f"got {mon.cell(row=22, column=3).value}")
    check("workbook: AGGREGATE-vs-SUM check cell says OK",
          mon.cell(row=23, column=3).value == "OK",
          f"got {mon.cell(row=23, column=3).value!r}")
    check("workbook: Monthly total margin = 22.85%",
          close(mon.cell(row=14, column=7).value, 0.2285, 0.001),
          f"got {mon.cell(row=14, column=7).value}")
    cat = wb["Category Mix"]
    check("workbook: Category Mix total = net revenue",
          close(cat.cell(row=7, column=3).value, net),
          f"got {cat.cell(row=7, column=3).value}")
    check("workbook: Category Mix shares sum to 100%",
          close(cat.cell(row=7, column=4).value, 1.0, 0.001),
          f"got {cat.cell(row=7, column=4).value}")
    check("workbook: Category Mix AGGREGATE total = net revenue",
          close(cat.cell(row=9, column=3).value, net),
          f"got {cat.cell(row=9, column=3).value}")
    check("workbook: Electronics is the top row of Category Mix",
          cat.cell(row=2, column=1).value == "Electronics")
    shutil.rmtree(recalc_dir)

    # ================= 7. Report PDF =================
    res = subprocess.run(["pdfinfo", str(PDF)], capture_output=True, text=True)
    pages = None
    for line in res.stdout.splitlines():
        if line.startswith("Pages:"):
            pages = int(line.split(":")[1].strip())
    check("pdf: exactly 2 pages", pages == 2, f"got {pages}")
    check("pdf: file is non-trivial (>20 KB)",
          PDF.stat().st_size > 20_000, f"{PDF.stat().st_size} bytes")
    res = subprocess.run(["pdftotext", str(PDF), "-"],
                         capture_output=True, text=True)
    text = res.stdout
    for needle in ["4,462,886", "March", "Electronics", "6", "4",
                   "Jhelum Store", "SAMPLE", "claims"]:
        check(f"pdf: text contains {needle!r}", needle in text)
    check("pdf: text shows the draft's overstated revenue next to the true one",
          "4,683,482" in text and "4,462,886" in text)

    # ================= 8. Docs match the numbers =================
    readme = (ROOT / "README.md").read_text()
    for needle in ["4,462,886", "753", "452", "6 PASS / 4 FAIL", "March 2026",
                   "Electronics", "Jhelum Store", "SAMPLE"]:
        check(f"readme: contains {needle!r}", needle in readme)
    note = (ROOT / "PACKAGE-NOTE.md").read_text()
    for needle in ["$20", "$65", "$140", "AI-generated", "Jhelum Store"]:
        check(f"package-note: contains {needle!r}", needle in note)
    data_readme = (ROOT / "data" / "README.md").read_text()
    check("data README: documents the discount columns",
          "discount_pct" in data_readme)
    check("data README: documents the money reconciliation",
          "list total" in data_readme.lower())
    draft_md = (ROOT / "outputs" / "draft_claims.md").read_text()
    check("draft md: labelled UNVERIFIED", "UNVERIFIED" in draft_md)
    # matplotlib 3.6.3 has no Python 3.12 wheel — a fresh clone could not
    # install requirements.txt at all (source build dies on freetype 2.6.1).
    reqs = (ROOT / "requirements.txt").read_text()
    check("requirements: matplotlib pinned to 3.8.4 (has a Python 3.12 wheel)",
          "matplotlib==3.8.4" in reqs)
    lic = (ROOT / "LICENSE").read_text()
    check("license: proprietary text (All Rights Reserved)",
          "All Rights Reserved" in lic
          and "Muhammad Hashir" in lic)
    check("summary: totals match the recompute",
          close(summary["totals"]["net_revenue_pkr"], net)
          and close(summary["totals"]["list_total_pkr"], list_total)
          and summary["totals"]["sale_lines"] == 753
          and summary["totals"]["orders"] == 452)

    # Round-2 regression: generated outputs must follow the data, not
    # the SAMPLE's names/shape (renamed/new groups must not crash or
    # silently drop), and August returns must be described as they are.
    builders = ""
    for name in ("draft_claims.py", "validate_claims.py",
                 "build_report.py", "build_workbook.py"):
        builders += (ROOT / "src" / name).read_text()
    check("regression: no sample category/channel literals in builders",
          "Groceries" not in builders and "Electronics" not in builders
          and "'Online'" not in builders and '"Online"' not in builders)
    check("regression: no hardcoded sample shape in builders/SQL",
          "753" not in builders
          and "2026-06" not in builders
          and "2026-12" not in builders
          and all("2026-06" not in (ROOT / "sql" / f).read_text()
                  and "2026-12" not in (ROOT / "sql" / f).read_text()
                  for f in ("02_growth.sql", "05_claims_truth.sql")))
    aug_ret = [r for r in sales if r["sale_date"][:7] == "2026-08"
               and r["returned"] == "1"]
    check("regression: August returns are 6 lines, none Electronics",
          len(aug_ret) == 6
          and all(r["category"] != "Electronics" for r in aug_ret)
          and close(sum(float(r["line_amount_pkr"]) for r in aug_ret),
                    54406.0))
    check("regression: README/data README describe August returns truly",
          "big-ticket Electronics" not in readme
          and "PKR 54,406" in readme
          and "single returned TV" not in data_readme)
    check("regression: load_data guards inputs before deleting the DB",
          "missing input file" in (ROOT / "src" / "load_data.py").read_text())

    # ================= result =================
    print(f"\n{CHECKS} checks, {len(FAILURES)} failures")
    if FAILURES:
        print("FAILURES:")
        for f in FAILURES:
            print("  -", f)
        sys.exit(1)
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()

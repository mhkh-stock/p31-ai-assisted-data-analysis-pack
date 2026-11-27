"""P31 — validate every AI draft claim against the data, twice.

For each of the ten claims in outputs/draft_claims.json this script
computes the TRUE value two independent ways — once from the SQLite
database via sql/05_claims_truth.sql, once from the raw CSVs in plain
Python — and the two must agree before any verdict is given. Then it
compares the draft's value with the true value and marks PASS / FAIL,
with the correction in plain English.

Outputs:
  outputs/claims_register.csv — one row per claim, machine-readable
  outputs/claims_register.md  — the human-readable register
  outputs/summary.json        — headline numbers + monthly/category/
                                channel tables for the charts, workbook
                                and report PDF

Usage:  python3 src/validate_claims.py
"""
import csv
import json
import sqlite3
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "jhelum.db"
DRAFT = ROOT / "outputs" / "draft_claims.json"
REGISTER_CSV = ROOT / "outputs" / "claims_register.csv"
REGISTER_MD = ROOT / "outputs" / "claims_register.md"
SUMMARY = ROOT / "outputs" / "summary.json"

MONTH_NAMES = ["January", "February", "March", "April", "May", "June",
               "July", "August", "September", "October", "November",
               "December"]


def money(n):
    return f"PKR {n:,.0f}"


def month_name(ym):
    y, m = ym.split("-")
    return f"{MONTH_NAMES[int(m) - 1]} {y}"


def read_sales():
    with open(ROOT / "data" / "raw" / "daily_sales.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["qty"] = int(r["qty"])
        r["unit_price_pkr"] = float(r["unit_price_pkr"])
        r["unit_cost_pkr"] = float(r["unit_cost_pkr"])
        r["discount_pct"] = float(r["discount_pct"])
        r["line_amount_pkr"] = float(r["line_amount_pkr"])
        r["returned"] = int(r["returned"])
        r["month"] = r["sale_date"][:7]
    return rows


def truth_from_csv(rows):
    """Every claim's true value, recomputed from the raw CSVs only."""
    kept = [r for r in rows if not r["returned"]]
    net = sum(r["line_amount_pkr"] for r in kept)
    h1 = sum(r["line_amount_pkr"] for r in kept if r["month"] <= "2026-06")
    h2 = sum(r["line_amount_pkr"] for r in kept if r["month"] > "2026-06")
    growth = 100.0 * (h2 - h1) / h1
    by_lines, by_rev = {}, {}
    for r in rows:
        by_lines[r["category"]] = by_lines.get(r["category"], 0) + 1
    for r in kept:
        by_rev[r["category"]] = by_rev.get(r["category"], 0) + r["line_amount_pkr"]
    top_lines = max(by_lines, key=by_lines.get)
    top_rev = max(by_rev, key=by_rev.get)
    by_month = {}
    for r in kept:
        by_month[r["month"]] = by_month.get(r["month"], 0) + r["line_amount_pkr"]
    best_month = max(by_month, key=by_month.get)
    ch_orders, ch_rev = {}, {}
    for r in rows:
        ch_orders.setdefault(r["channel"], set()).add(r["order_id"])
    for r in kept:
        ch_rev[r["channel"]] = ch_rev.get(r["channel"], 0) + r["line_amount_pkr"]
    top_orders = max(ch_orders, key=lambda c: len(ch_orders[c]))
    top_rev_ch = max(ch_rev, key=ch_rev.get)
    disc = [r["line_amount_pkr"] for r in rows if r["discount_pct"] > 0]
    full = [r["line_amount_pkr"] for r in rows if r["discount_pct"] == 0]
    disc_avg = sum(disc) / len(disc)
    full_avg = sum(full) / len(full)
    overall_avg = sum(r["line_amount_pkr"] for r in rows) / len(rows)
    wd = sum(r["line_amount_pkr"] for r in kept
             if date.fromisoformat(r["sale_date"]).weekday() < 5)
    weekday_share = 100.0 * wd / net
    gross = sum(r["line_amount_pkr"] for r in rows)
    ret = sum(r["line_amount_pkr"] for r in rows if r["returned"])
    returns_rate = 100.0 * ret / gross
    margin = {}
    for r in kept:
        cat = r["category"]
        rev, prof = margin.get(cat, (0.0, 0.0))
        margin[cat] = (rev + r["line_amount_pkr"],
                       prof + r["line_amount_pkr"] - r["qty"] * r["unit_cost_pkr"])
    margins = {c: 100.0 * p / v for c, (v, p) in margin.items()}
    top_margin = max(margins, key=margins.get)
    first = {}
    for r in sorted(rows, key=lambda x: x["sale_date"]):
        first.setdefault(r["customer_id"], r["month"])
    rep = {}
    for mon in ("2026-01", "2026-12"):
        custs = {r["customer_id"] for r in rows if r["month"] == mon}
        new = sum(1 for c in custs if first[c] == mon)
        rep[mon] = 100.0 * (len(custs) - new) / len(custs) if custs else 0.0
    return {
        "C1": net, "C2": growth, "C3": top_rev, "C4": best_month,
        "C5": top_orders, "C6": disc_avg, "C7": weekday_share,
        "C8": returns_rate, "C9": margins[top_margin], "C10": rep["2026-12"],
        "_extra": {"top_lines": top_lines, "top_rev_ch": top_rev_ch,
                   "full_avg": full_avg, "overall_avg": overall_avg,
                   "top_margin": top_margin, "rep_jan": rep["2026-01"],
                   "by_month": by_month, "by_rev": by_rev,
                   "by_lines": by_lines, "net": net, "gross": gross,
                   "returns": ret, "h1": h1, "h2": h2,
                   "ch_orders": {c: len(v) for c, v in ch_orders.items()},
                   "ch_rev": ch_rev, "margins": margins},
    }


def truth_from_sql():
    """The same true values, from the database via sql/05_claims_truth.sql."""
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    sql_text = (ROOT / "sql" / "05_claims_truth.sql").read_text()
    # The file is a sequence of single SELECTs separated by blank lines
    # and comments; split on semicolons and run each statement.
    out = {}
    for stmt in sql_text.split(";"):
        lines = [l for l in stmt.splitlines()
                 if not l.strip().startswith("--")]
        clean = "\n".join(lines).strip()
        if not clean.upper().startswith("SELECT"):
            continue
        row = conn.execute(clean).fetchone()
        d = dict(row)
        out[d["claim_id"]] = {k: v for k, v in d.items() if k != "claim_id"}
    conn.close()
    return out


def main():
    rows = read_sales()
    draft = json.loads(DRAFT.read_text())
    csv_truth = truth_from_csv(rows)
    sql_truth = truth_from_sql()
    extra = csv_truth["_extra"]

    # ---- cross-check: SQL truth vs CSV truth must agree ----
    cross = {}
    cross["C1"] = (sql_truth["C1"]["true_value"], csv_truth["C1"])
    cross["C2"] = (sql_truth["C2"]["true_value"], csv_truth["C2"])
    cross["C3"] = (sql_truth["C3"]["true_value"], csv_truth["C3"])
    cross["C4"] = (sql_truth["C4"]["true_value"], csv_truth["C4"])
    cross["C5"] = (sql_truth["C5"]["true_value_orders"], csv_truth["C5"])
    cross["C6"] = (sql_truth["C6"]["true_value_discounted"], csv_truth["C6"])
    cross["C7"] = (sql_truth["C7"]["true_value"], csv_truth["C7"])
    cross["C8"] = (sql_truth["C8"]["true_value"], csv_truth["C8"])
    cross["C9"] = (sql_truth["C9"]["true_value"], extra["top_margin"])
    cross["C10"] = (sql_truth["C10"]["true_value_dec"], csv_truth["C10"])
    for cid, (a, b) in cross.items():
        if isinstance(a, str):
            assert a == b, f"{cid}: SQL {a!r} != CSV {b!r}"
        else:
            assert abs(a - b) <= 0.5, f"{cid}: SQL {a} != CSV {b}"

    # ---- verdicts ----
    # (claim, true value, true text, tolerance, correction)
    t = csv_truth
    list_total = sum(r["qty"] * r["unit_price_pkr"] for r in rows)
    discounts_total = sum(r["qty"] * r["unit_price_pkr"] * r["discount_pct"] / 100 for r in rows)
    verdicts = {
        "C1": (t["C1"], money(t["C1"]), max(1.0, 0.005 * t["C1"]),
               f"The draft quoted the list total {money(list_total)} — it never subtracted discounts "
               f"({money(discounts_total)}) or returns "
               f"({money(extra['returns'])}). True net revenue is {money(t['C1'])}, "
               f"{money(list_total - t['C1'])} lower than the draft."),
        "C2": (t["C2"], f"{t['C2']:+.1f}%", 0.1,
               f"Confirmed: H2 net revenue {money(extra['h2'])} beat H1 {money(extra['h1'])} by {t['C2']:.1f}%."),
        "C3": (t["C3"], t["C3"], None,
               f"Groceries has the most sale lines ({extra['by_lines']['Groceries']} of {len(rows)}), but "
               f"Electronics earns the most money — {money(extra['by_rev']['Electronics'])} of net revenue "
               f"against Groceries' {money(extra['by_rev']['Groceries'])}. Lines are not money."),
        "C4": (t["C4"], month_name(t["C4"]), None,
               f"December made {money(extra['by_month']['2026-12'])}; {month_name(t['C4'])} made "
               f"{money(extra['by_month'][t['C4']])} — the year's best month by "
               f"{money(extra['by_month'][t['C4']] - extra['by_month']['2026-12'])}. The draft assumed the latest month was the best."),
        "C5": (t["C5"], "Online (by orders)", None,
               f"True on orders — Online took {extra['ch_orders']['Online']} orders against the Store's "
               f"{extra['ch_orders']['Store']}. But on money the Store leads: "
               f"{money(extra['ch_rev']['Store'])} against Online's {money(extra['ch_rev']['Online'])}. "
               f"Online baskets are smaller; 'biggest channel' depends on the question."),
        "C6": (t["C6"], money(t["C6"]), max(1.0, 0.005 * t["C6"]),
               f"Discounted lines average {money(t['C6'])} per line — less than full-price lines at "
               f"{money(extra['full_avg'])}. Discounts go mostly to cheap Groceries lines, so they pull the "
               f"average down, not up. The draft quoted the overall average ({money(extra['overall_avg'])}) as if it were the discounted average."),
        "C7": (t["C7"], f"{t['C7']:.1f}%", 0.5,
               f"Confirmed: weekdays carry {t['C7']:.1f}% of net revenue; weekends {100 - t['C7']:.1f}%."),
        "C8": (t["C8"], f"{t['C8']:.1f}%", 0.2,
               f"Confirmed: returns are {t['C8']:.1f}% of gross sales — below 5%. "
               f"That is {money(extra['returns'])} of {money(extra['gross'])} gross."),
        "C9": (t["C9"], f"{t['C9']:.1f}%", 0.2,
               f"Confirmed: {extra['top_margin']} has the highest gross margin at {t['C9']:.1f}%."),
        "C10": (t["C10"], f"{t['C10']:.1f}% (Dec)", 0.5,
               f"Confirmed: the repeat rate rose from {extra['rep_jan']:.0f}% in January to {t['C10']:.1f}% in December."),
    }

    register = []
    for c in draft["claims"]:
        cid = c["id"]
        true_value, true_text, tol, correction = verdicts[cid]
        if c["kind"] == "text":
            passed = (c["draft_value"] == true_value)
        else:
            passed = abs(c["draft_value"] - true_value) <= tol
        register.append({
            "claim_id": cid,
            "topic": c["topic"],
            "claim": c["claim"],
            "draft_value": c["draft_value"],
            "draft_text": c["draft_text"],
            "true_value": true_value,
            "true_text": true_text,
            "unit": c["unit"],
            "verdict": "PASS" if passed else "FAIL",
            "correction": correction,
        })

    # ---- register files ----
    fields = ["claim_id", "topic", "claim", "draft_value", "draft_text",
              "true_value", "true_text", "unit", "verdict", "correction"]
    with open(REGISTER_CSV, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(register)
    n_pass = sum(1 for r in register if r["verdict"] == "PASS")
    md = ["# Claims Register — Jhelum Store, 2026 (VALIDATED)",
          "",
          "Every claim from the AI draft (`outputs/draft_claims.md`, labelled",
          "UNVERIFIED) re-checked against the database and independently",
          "against the raw CSVs. PASS means the draft's number survived the",
          "check; FAIL means it did not, and the correction states the true",
          "number. Four of the ten claims failed.",
          "",
          f"**Result: {n_pass} PASS / {len(register) - n_pass} FAIL.**",
          "",
          "| Claim | Draft said | True value | Verdict | Correction |",
          "|---|---|---|---|---|",
          ]
    for r in register:
        md.append(f"| {r['claim_id']} {r['topic']} | {r['draft_text']} | "
                  f"{r['true_text']} | **{r['verdict']}** | {r['correction']} |")
    md += ["",
           "## What the four failures have in common",
           "",
           "Three of them are the same mistake in different clothes: the draft",
           "counted the wrong thing — list price instead of money kept (C1),",
           "sale lines instead of revenue (C3), the latest month instead of",
           "the best month (C4). The fourth (C6) quoted an average for the",
           "wrong group. None of them is a rounding error; all four change",
           "what a manager would do next.",
           ""]
    REGISTER_MD.write_text("\n".join(md))

    # ---- summary.json for charts / workbook / report ----
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    monthly = [dict(r) for r in conn.execute(
        "SELECT * FROM monthly_kpi ORDER BY month")]
    kept = [r for r in rows if not r["returned"]]
    cat_annual = [dict(r) for r in conn.execute(
        """SELECT p.category, COUNT(*) AS sale_lines,
                  ROUND(SUM(CASE WHEN f.returned = 0 THEN f.line_amount_pkr ELSE 0 END), 2)
                      AS net_revenue_pkr,
                  ROUND(SUM(CASE WHEN f.returned = 0 THEN f.gross_profit_pkr ELSE 0 END), 2)
                      AS gross_profit_pkr
           FROM fact_sales f JOIN dim_product p ON p.product_key = f.product_key
           GROUP BY p.category ORDER BY net_revenue_pkr DESC""")]
    conn.close()
    totals = {
        "sale_lines": len(rows),
        "orders": len({r["order_id"] for r in rows}),
        "customers": len({r["customer_id"] for r in rows}),
        "list_total_pkr": round(sum(r["qty"] * r["unit_price_pkr"] for r in rows), 2),
        "discounts_pkr": round(sum(r["qty"] * r["unit_price_pkr"] * r["discount_pct"] / 100 for r in rows), 2),
        "gross_sales_pkr": round(extra["gross"], 2),
        "returns_pkr": round(extra["returns"], 2),
        "net_revenue_pkr": round(t["C1"], 2),
        "gross_profit_pkr": round(sum(r["line_amount_pkr"] - r["qty"] * r["unit_cost_pkr"] for r in kept), 2),
        "returned_lines": sum(r["returned"] for r in rows),
        "discounted_lines": sum(1 for r in rows if r["discount_pct"] > 0),
    }
    totals["gross_margin_pct"] = round(
        100.0 * totals["gross_profit_pkr"] / totals["net_revenue_pkr"], 2)
    totals["returns_rate_pct"] = round(
        100.0 * totals["returns_pkr"] / totals["gross_sales_pkr"], 2)
    totals["avg_order_value_pkr"] = round(
        totals["net_revenue_pkr"] / totals["orders"], 2)
    summary = {
        "shop": "Jhelum Store (SAMPLE)",
        "year": 2026,
        "totals": totals,
        "claims_pass": n_pass,
        "claims_fail": len(register) - n_pass,
        "claims": register,
        "monthly": monthly,
        "category_annual": cat_annual,
        "best_month": {"month": t["C4"], "net_revenue_pkr": round(extra["by_month"][t["C4"]], 2)},
        "h1_net_pkr": round(extra["h1"], 2),
        "h2_net_pkr": round(extra["h2"], 2),
        "h2_vs_h1_pct": round(t["C2"], 2),
        "channel": {"orders": extra["ch_orders"], "revenue": {k: round(v, 2) for k, v in extra["ch_rev"].items()}},
        "discount": {"discounted_avg_line_pkr": round(t["C6"], 2),
                     "fullprice_avg_line_pkr": round(extra["full_avg"], 2),
                     "overall_avg_line_pkr": round(extra["overall_avg"], 2)},
        "weekday_share_pct": round(t["C7"], 1),
        "narrative": [
            f"Jhelum Store made {money(t['C1'])} in net revenue in 2026 across "
            f"{totals['orders']} orders — not the {money(sum(r['qty'] * r['unit_price_pkr'] for r in rows))} the AI draft first claimed.",
            f"{month_name(t['C4'])} was the best month ({money(extra['by_month'][t['C4']])}), not December.",
            f"Electronics is the top category by money ({money(extra['by_rev']['Electronics'])}), "
            f"though Groceries has the most sale lines.",
            "Discounts do not lift basket value here: discounted lines average "
            f"{money(t['C6'])} against {money(extra['full_avg'])} for full-price lines.",
        ],
    }
    SUMMARY.write_text(json.dumps(summary, indent=2))
    print(f"validated {len(register)} claims: {n_pass} PASS, "
          f"{len(register) - n_pass} FAIL -> {REGISTER_CSV.name}, "
          f"{REGISTER_MD.name}, {SUMMARY.name}")


if __name__ == "__main__":
    main()

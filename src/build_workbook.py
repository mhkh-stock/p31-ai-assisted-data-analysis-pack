"""P31 — build the live-formula Excel workbook (openpyxl).

Sheets:
  Cover           — what this is, headline numbers, how to use it
  Claims Register — the 10 claims: draft value, true value, and a
                    VERDICT column that is a live formula (it
                    recomputes PASS / FAIL from the two values, so
                    the workbook proves the verdicts itself)
  Monthly         — 12 months of KPIs + totals row (SUM formulas) +
                    a live-checks block using MAXIFS / MINIFS /
                    AGGREGATE (written with the _xlfn. prefix so
                    LibreOffice recalculates them — see the P12
                    workbook lesson)
  Category Mix    — annual mix with share formulas + AGGREGATE total
  Data Dictionary — every column, defined

Every value comes from outputs/summary.json (which comes from the
validated database) — nothing is typed here. Formulas are the
point: src/checks.py recalculates this workbook in LibreOffice
and compares every formula result with the independent recompute.

Usage:  python3 src/build_workbook.py
"""
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs" / "ai_assisted_analysis_SAMPLE.xlsx"

NAVY = "1F3864"
TEAL = "1F7A6D"
GREEN = "1F7A3A"
RED = "B3261E"
LIGHT = "E8EDF3"
WHITE = "FFFFFF"

TITLE_FONT = Font(name="Calibri", size=16, bold=True, color=NAVY)
H_FONT = Font(name="Calibri", size=12, bold=True, color=NAVY)
HDR_FONT = Font(name="Calibri", size=10, bold=True, color=WHITE)
HDR_FILL = PatternFill("solid", fgColor=NAVY)
BODY_FONT = Font(name="Calibri", size=10)
BOLD_FONT = Font(name="Calibri", size=10, bold=True)
SMALL_FONT = Font(name="Calibri", size=9, color="404040")
WRAP = Alignment(wrap_text=True, vertical="top")
WRAP_C = Alignment(wrap_text=True, vertical="top", horizontal="center")

MONTH_NAMES = ["January", "February", "March", "April", "May", "June",
               "July", "August", "September", "October", "November",
               "December"]


def money(n):
    return f"PKR {n:,.0f}"


def header_row(ws, row, labels, widths=None):
    for i, label in enumerate(labels, start=1):
        c = ws.cell(row=row, column=i, value=label)
        c.font = HDR_FONT
        c.fill = HDR_FILL
        c.alignment = WRAP_C
    if widths:
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w


def main():
    s = json.loads((ROOT / "outputs" / "summary.json").read_text())
    t = s["totals"]
    wb = Workbook()

    # ================= Cover =================
    ws = wb.active
    ws.title = "Cover"
    ws["A1"] = "AI-Assisted Data Analysis Pack — Jhelum Store, 2026"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = "SAMPLE delivery — AI-drafted analysis, every claim human-validated by code"
    ws["A2"].font = Font(name="Calibri", size=11, italic=True, color="404040")
    ws["A4"] = ("The AI draft made 10 confident claims about this shop's year. "
                f"{s['claims_pass']} survived the check; {s['claims_fail']} did not — "
                "the draft quoted the list total "
                f"({money(s['totals']['list_total_pkr'] - s['totals']['net_revenue_pkr'])} "
                "above true net revenue) and every failed claim is corrected "
                "in plain English. The corrections are the product: see the "
                "Claims Register sheet.")
    ws["A4"].alignment = WRAP
    ws.merge_cells("A4:F4")
    ws.row_dimensions[4].height = 45
    ws["A6"] = "Headline numbers (validated — all from the database, Jan–Dec 2026)"
    ws["A6"].font = H_FONT
    headline = [
        ("Net revenue", money(t["net_revenue_pkr"])),
        ("List total (what the draft quoted)", money(t["list_total_pkr"])),
        ("Discounts given", money(t["discounts_pkr"])),
        ("Returns", f"{money(t['returns_pkr'])}  ({t['returns_rate_pct']:.2f}% of gross)"),
        ("Gross profit / margin", f"{money(t['gross_profit_pkr'])}  ({t['gross_margin_pct']:.2f}%)"),
        ("Orders / sale lines / customers",
         f"{t['orders']} / {t['sale_lines']} / {t['customers']}"),
        ("Average order value", money(t["avg_order_value_pkr"])),
        ("Best month", f"{s['best_month']['month']} — {money(s['best_month']['net_revenue_pkr'])}"),
        ("H2 vs H1 revenue growth", f"{s['h2_vs_h1_pct']:+.1f}%"),
        ("AI claims validated", f"{s['claims_pass']} PASS / {s['claims_fail']} FAIL of 10"),
    ]
    for i, (k, v) in enumerate(headline, start=7):
        ws.cell(row=i, column=1, value=k).font = BOLD_FONT
        ws.cell(row=i, column=2, value=v).font = BODY_FONT
    # NOTE: do NOT merge A7:A16 — a vertical merge here discards the
    # labels in A8:A16 (openpyxl keeps only the top-left cell's value),
    # leaving the headline numbers in column B with no labels.
    r = 18
    ws.cell(row=r, column=1, value="What's inside").font = H_FONT
    for j, line in enumerate([
        "Claims Register — the 10 draft claims, draft vs true value, live-formula verdict, correction.",
        f"Monthly — {len(s['monthly'])} months of KPIs with live totals and a MAXIFS / MINIFS / AGGREGATE check block.",
        "Category Mix — annual revenue by category, share formulas, AGGREGATE total.",
        "Data Dictionary — every column in the source files and this workbook, defined.",
    ], start=r + 1):
        ws.cell(row=j, column=1, value="•  " + line).font = BODY_FONT
        ws.merge_cells(start_row=j, start_column=1, end_row=j, end_column=6)
        ws.cell(row=j, column=1).alignment = WRAP
    ws.cell(row=r + 6, column=1,
           value=f"SAMPLE data: Jhelum Store is fictional; the {t['sale_lines']} sale lines were generated "
                 "in this repo (seed 31) and are labelled SAMPLE. The method — draft, then "
                 "validate every claim against the database — is what a real client gets, "
                 "run on their own sales export.").font = SMALL_FONT
    ws.merge_cells(start_row=r + 6, start_column=1, end_row=r + 6, end_column=6)
    ws.cell(row=r + 6, column=1).alignment = WRAP
    ws.row_dimensions[r + 6].height = 30
    ws.column_dimensions["A"].width = 42
    ws.column_dimensions["B"].width = 52
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 18
    ws.column_dimensions["E"].width = 18
    ws.column_dimensions["F"].width = 18

    # ================= Claims Register =================
    ws = wb.create_sheet("Claims Register")
    header_row(ws, 1,
               ["Claim", "Topic", "Draft value", "True value", "Tolerance",
                "Verdict (live formula)", "Correction"],
               widths=[9, 24, 18, 18, 12, 20, 110])
    fmt = {"C1": "#,##0", "C2": '0.00"%"', "C6": "#,##0",
           "C7": '0.0"%"', "C8": '0.00"%"', "C9": '0.00"%"', "C10": '0.0"%"'}
    for i, c in enumerate(s["claims"], start=2):
        ws.cell(row=i, column=1, value=c["claim_id"]).font = BOLD_FONT
        ws.cell(row=i, column=2, value=c["topic"]).font = BODY_FONT
        ws.cell(row=i, column=2).alignment = WRAP
        dv, tv = c["draft_value"], c["true_value"]
        ws.cell(row=i, column=3, value=dv).font = BODY_FONT
        ws.cell(row=i, column=4, value=tv).font = BODY_FONT
        if c["claim_id"] in fmt:
            ws.cell(row=i, column=3).number_format = fmt[c["claim_id"]]
            ws.cell(row=i, column=4).number_format = fmt[c["claim_id"]]
        # tolerance: numeric claims only (text claims compare exactly)
        tol_map = {"C2": 0.1, "C7": 0.5, "C8": 0.2, "C9": 0.2, "C10": 0.5}
        if c["claim_id"] in ("C1", "C6"):
            tol_map[c["claim_id"]] = max(1.0, 0.005 * tv)
        tol = tol_map.get(c["claim_id"])
        if tol is not None:
            ws.cell(row=i, column=5, value=tol).font = BODY_FONT
            ws.cell(row=i, column=5).number_format = "#,##0.00"
        ws.cell(row=i, column=6,
               value=f'=IF(ISTEXT(C{i}),IF(EXACT(C{i},D{i}),"PASS","FAIL"),'
                     f'IF(ABS(C{i}-D{i})<=E{i},"PASS","FAIL"))').font = BOLD_FONT
        ws.cell(row=i, column=6).alignment = WRAP_C
        ws.cell(row=i, column=7, value=c["correction"]).font = BODY_FONT
        ws.cell(row=i, column=7).alignment = WRAP
        ws.row_dimensions[i].height = 42
    r = 12
    ws.cell(row=r, column=1, value="").font = BOLD_FONT
    ws.cell(row=r, column=2, value="PASS count").font = BOLD_FONT
    ws.cell(row=r, column=6, value='=COUNTIF(F2:F11,"PASS")').font = BOLD_FONT
    ws.cell(row=r + 1, column=2, value="FAIL count").font = BOLD_FONT
    ws.cell(row=r + 1, column=6, value='=COUNTIF(F2:F11,"FAIL")').font = BOLD_FONT
    ws.cell(row=r + 2, column=2,
           value="Verdicts are formulas, not typed text: change a draft or true "
                 "value and the verdict recomputes.").font = SMALL_FONT
    ws.merge_cells(start_row=r + 2, start_column=2, end_row=r + 2, end_column=7)

    # ================= Monthly =================
    ws = wb.create_sheet("Monthly")
    header_row(ws, 1,
               ["Month", "Orders", "Net revenue (PKR)", "Gross sales (PKR)",
                "Returns (PKR)", "Gross profit (PKR)", "Gross margin %",
                "Avg order value (PKR)", "New customers", "Repeat rate %",
                "MoM growth %"],
               widths=[12, 10, 18, 18, 16, 18, 14, 18, 14, 13, 13])
    for i, m in enumerate(s["monthly"], start=2):
        ws.cell(row=i, column=1, value=m["month"]).font = BODY_FONT
        ws.cell(row=i, column=2, value=m["orders"]).font = BODY_FONT
        ws.cell(row=i, column=3, value=m["net_revenue_pkr"]).font = BODY_FONT
        ws.cell(row=i, column=3).number_format = "#,##0"
        ws.cell(row=i, column=4, value=m["gross_sales_pkr"]).font = BODY_FONT
        ws.cell(row=i, column=4).number_format = "#,##0"
        ws.cell(row=i, column=5, value=m["returns_pkr"]).font = BODY_FONT
        ws.cell(row=i, column=5).number_format = "#,##0"
        ws.cell(row=i, column=6, value=m["gross_profit_pkr"]).font = BODY_FONT
        ws.cell(row=i, column=6).number_format = "#,##0"
        ws.cell(row=i, column=7, value=m["gross_margin_pct"] / 100).font = BODY_FONT
        ws.cell(row=i, column=7).number_format = "0.00%"
        ws.cell(row=i, column=8, value=m["avg_order_value_pkr"]).font = BODY_FONT
        ws.cell(row=i, column=8).number_format = "#,##0"
        ws.cell(row=i, column=9, value=m["new_customers"]).font = BODY_FONT
        ws.cell(row=i, column=10, value=m["repeat_rate_pct"] / 100).font = BODY_FONT
        ws.cell(row=i, column=10).number_format = "0.0%"
        if i > 2:
            ws.cell(row=i, column=11,
                   value=f"=IF(C{i-1}=0,\"\",(C{i}-C{i-1})/C{i-1})").font = BODY_FONT
            ws.cell(row=i, column=11).number_format = "+0.0%;-0.0%"
        else:
            ws.cell(row=i, column=11, value="—").font = BODY_FONT
    n_months = len(s["monthly"])
    last = 1 + n_months          # last monthly row
    r = last + 1                 # total row
    ws.cell(row=r, column=1,
            value=f"{s['monthly'][-1]['month'][:4]} TOTAL").font = BOLD_FONT
    for col in ("B", "C", "D", "E", "F"):
        ws.cell(row=r, column=ord(col) - 64,
               value=f"=SUM({col}2:{col}{last})").font = BOLD_FONT
        ws.cell(row=r, column=ord(col) - 64).number_format = "#,##0"
    ws.cell(row=r, column=7, value=f"=IF(C{r}=0,\"\",F{r}/C{r})").font = BOLD_FONT
    ws.cell(row=r, column=7).number_format = "0.00%"
    ws.cell(row=r, column=8, value=f"=IF(B{r}=0,\"\",C{r}/B{r})").font = BOLD_FONT
    ws.cell(row=r, column=8).number_format = "#,##0"
    ws.cell(row=r, column=9, value=f"=SUM(I2:I{last})").font = BOLD_FONT
    ws.cell(row=r, column=10, value=f"=AVERAGE(J2:J{last})").font = BOLD_FONT
    ws.cell(row=r, column=10).number_format = "0.0%"
    ws.cell(row=r, column=11, value=f"=IF(C2=0,\"\",(C{last}-C2)/C2)").font = BOLD_FONT
    ws.cell(row=r, column=11).number_format = "+0.0%;-0.0%"
    # ---- live-checks block: MAXIFS / MINIFS / AGGREGATE ----
    r = last + 3
    ws.cell(row=r, column=1, value="Live checks (formulas — recalculated, not typed)").font = H_FONT
    year = s["monthly"][-1]["month"][:4]
    checks = [
        ("Best month revenue (MAXIFS)",
         f"=_xlfn.MAXIFS(C2:C{last},A2:A{last},\"{year}*\")", "#,##0"),
        ("Best month", f"=INDEX(A2:A{last},MATCH(MAX(C2:C{last}),C2:C{last},0))", None),
        ("Weakest month revenue (MINIFS)",
         f"=_xlfn.MINIFS(C2:C{last},A2:A{last},\"{year}*\")", "#,##0"),
        ("Weakest month", f"=INDEX(A2:A{last},MATCH(MIN(C2:C{last}),C2:C{last},0))", None),
        ("Total net revenue (AGGREGATE SUM)",
         f"=_xlfn.AGGREGATE(9,6,C2:C{last})", "#,##0"),
        ("Average monthly net (AGGREGATE AVERAGE)",
         f"=_xlfn.AGGREGATE(1,6,C2:C{last})", "#,##0"),
        ("AGGREGATE total = SUM total?",
         f"=IF(ABS(C{r + 5}-C{last + 1})<0.01,\"OK\",\"CHECK\")", None),
    ]
    for j, (label, formula, fmt) in enumerate(checks, start=r + 1):
        ws.cell(row=j, column=1, value=label).font = BODY_FONT
        ws.merge_cells(start_row=j, start_column=1, end_row=j, end_column=2)
        ws.cell(row=j, column=3, value=formula).font = BOLD_FONT
        if fmt:
            ws.cell(row=j, column=3).number_format = fmt

    # ================= Category Mix =================
    ws = wb.create_sheet("Category Mix")
    header_row(ws, 1,
               ["Category", "Sale lines", "Net revenue (PKR)", "Share",
                "Gross margin %", "Gross profit (PKR)"],
               widths=[18, 12, 20, 10, 15, 20])
    n_cats = len(s["category_annual"])
    cat_last = 1 + n_cats
    for i, c in enumerate(s["category_annual"], start=2):
        ws.cell(row=i, column=1, value=c["category"]).font = BODY_FONT
        ws.cell(row=i, column=2, value=c["sale_lines"]).font = BODY_FONT
        ws.cell(row=i, column=3, value=c["net_revenue_pkr"]).font = BODY_FONT
        ws.cell(row=i, column=3).number_format = "#,##0"
        ws.cell(row=i, column=4,
               value=f"=IF(SUM($C$2:$C${cat_last})=0,\"\",C{i}/SUM($C$2:$C${cat_last}))").font = BODY_FONT
        ws.cell(row=i, column=4).number_format = "0.0%"
        margin = c["gross_profit_pkr"] / c["net_revenue_pkr"] if c["net_revenue_pkr"] else 0
        ws.cell(row=i, column=5, value=margin).font = BODY_FONT
        ws.cell(row=i, column=5).number_format = "0.0%"
        ws.cell(row=i, column=6, value=c["gross_profit_pkr"]).font = BODY_FONT
        ws.cell(row=i, column=6).number_format = "#,##0"
    r = cat_last + 1
    ws.cell(row=r, column=1, value="TOTAL").font = BOLD_FONT
    ws.cell(row=r, column=2, value=f"=SUM(B2:B{cat_last})").font = BOLD_FONT
    ws.cell(row=r, column=3, value=f"=SUM(C2:C{cat_last})").font = BOLD_FONT
    ws.cell(row=r, column=3).number_format = "#,##0"
    ws.cell(row=r, column=4, value=f"=SUM(D2:D{cat_last})").font = BOLD_FONT
    ws.cell(row=r, column=4).number_format = "0.0%"
    ws.cell(row=r, column=6, value=f"=SUM(F2:F{cat_last})").font = BOLD_FONT
    ws.cell(row=r, column=6).number_format = "#,##0"
    ws.cell(row=r + 2, column=1, value="Total net revenue (AGGREGATE SUM)").font = BODY_FONT
    ws.cell(row=r + 2, column=3,
            value=f"=_xlfn.AGGREGATE(9,6,C2:C{cat_last})").font = BOLD_FONT
    ws.cell(row=r + 2, column=3).number_format = "#,##0"

    # ================= Data Dictionary =================
    ws = wb.create_sheet("Data Dictionary")
    header_row(ws, 1, ["Where", "Column", "Type", "Meaning"],
               widths=[18, 26, 12, 90])
    rows = [
        ("daily_sales.csv", "order_id", "text", "Order the line belongs to (ORD-YYYYMMDD-nnnn)."),
        ("daily_sales.csv", "sale_date", "date", "Sale date, ISO YYYY-MM-DD, Jan–Dec 2026."),
        ("daily_sales.csv", "customer_id", "text", "Customer (CUST-nnn). First order = new, later = repeat."),
        ("daily_sales.csv", "channel", "text",
         "Sales channel, as named in the file: "
         + ", ".join(sorted(s["channel"]["orders"])) + "."),
        ("daily_sales.csv", "product / category", "text",
         f"Product sold and its category ({len(s['category_annual'])} categories)."),
        ("daily_sales.csv", "qty", "integer", "Units on the line."),
        ("daily_sales.csv", "unit_price_pkr", "number", "List price per unit, before discount."),
        ("daily_sales.csv", "unit_cost_pkr", "number", "Cost per unit = list price x (1 - category margin), jittered ±2%."),
        ("daily_sales.csv", "discount_pct", "number", "Discount on the line: 0, 5 or 10."),
        ("daily_sales.csv", "line_amount_pkr", "number", "Amount paid: qty x unit_price x (1 - discount_pct/100)."),
        ("daily_sales.csv", "returned", "0 / 1", "1 = the line was returned in full; it earns no revenue."),
        ("Claims Register", "Draft value", "number / text", "What the AI draft claimed, exactly as drafted."),
        ("Claims Register", "True value", "number / text", "Recomputed from the database and independently from the CSVs."),
        ("Claims Register", "Tolerance", "number", "How close the draft must be to count as PASS (numeric claims only)."),
        ("Claims Register", "Verdict", "formula", "Live formula: PASS when draft matches true within tolerance (or exactly, for text)."),
        ("Monthly", "Net revenue", "PKR", "Gross sales after discount, minus returns. Returned lines earn nothing."),
        ("Monthly", "Gross margin %", "percent", "Gross profit on kept lines ÷ net revenue."),
        ("Monthly", "Repeat rate %", "percent", "Repeat customers ÷ active customers in the month."),
    ]
    for i, (where, col, typ, meaning) in enumerate(rows, start=2):
        ws.cell(row=i, column=1, value=where).font = BODY_FONT
        ws.cell(row=i, column=2, value=col).font = BOLD_FONT
        ws.cell(row=i, column=3, value=typ).font = BODY_FONT
        ws.cell(row=i, column=4, value=meaning).font = BODY_FONT
        ws.cell(row=i, column=4).alignment = WRAP

    wb.save(OUT)
    print(f"workbook -> {OUT.name}")


if __name__ == "__main__":
    main()

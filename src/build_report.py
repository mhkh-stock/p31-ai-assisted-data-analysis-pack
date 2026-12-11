"""P31 — build the validated analysis report PDF (reportlab, 2 pages).

Page 1: what the AI draft claimed, what the check found — the claims
verdict table plus the two money claims the draft got wrong, charted.
Page 2: the year in numbers (monthly table + trend chart), what the
corrections change, and the method. Every number comes from
outputs/summary.json (which comes from the validated database) —
nothing is typed here. The report must be exactly 2 pages;
src/checks.py verifies the page count with pdfinfo.

Usage:  python3 src/build_report.py
"""
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (Image, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs" / "ai_assisted_analysis_SAMPLE.pdf"

NAVY = colors.HexColor("#1F3864")
GREEN = colors.HexColor("#1F7A3A")
RED = colors.HexColor("#B3261E")
GREY = colors.HexColor("#404040")
LIGHT = colors.HexColor("#E8EDF3")
GREEN_BG = colors.HexColor("#D9EAD3")
RED_BG = colors.HexColor("#F4CCCC")

RAG_FONT = {"PASS": GREEN, "FAIL": RED}
RAG_FILL = {"PASS": GREEN_BG, "FAIL": RED_BG}


def money(n):
    return f"PKR {n:,.0f}"


def month_name(ym):
    names = ["January", "February", "March", "April", "May", "June",
             "July", "August", "September", "October", "November",
             "December"]
    y, m = ym.split("-")
    return f"{names[int(m) - 1]} {y}"


def main():
    s = json.loads((ROOT / "outputs" / "summary.json").read_text())
    t = s["totals"]
    claims = s["claims"]

    styles = {
        "title": ParagraphStyle("title", fontName="Helvetica-Bold",
                                fontSize=16, leading=19, textColor=NAVY),
        "sub": ParagraphStyle("sub", fontName="Helvetica", fontSize=9.5,
                              leading=12, textColor=GREY),
        "h": ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=10.5,
                            leading=13, textColor=NAVY, spaceBefore=6,
                            spaceAfter=3),
        "body": ParagraphStyle("body", fontName="Helvetica", fontSize=9,
                               leading=12.5, textColor=colors.black,
                               spaceAfter=3),
        "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=8.5,
                               leading=10.5),
        "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold",
                                fontSize=8.5, leading=10.5),
        "cellc": ParagraphStyle("cellc", fontName="Helvetica", fontSize=8.5,
                                leading=10.5, alignment=1),
        "cellcb": ParagraphStyle("cellcb", fontName="Helvetica-Bold",
                                 fontSize=8.5, leading=10.5, alignment=1),
        "box": ParagraphStyle("box", fontName="Helvetica", fontSize=8.5,
                              leading=11.5, textColor=colors.black),
        "foot": ParagraphStyle("foot", fontName="Helvetica", fontSize=8,
                               leading=10, textColor=GREY),
    }

    story = []
    story.append(Paragraph(
        "AI-Assisted Data Analysis — Jhelum Store, 2026", styles["title"]))
    story.append(Paragraph(
        "AI speed, with numbers you can trust: an AI draft made 10 claims about the "
        "shop's year. Every one was re-checked against the data — "
        f"<b>{s['claims_pass']} passed, {s['claims_fail']} failed</b> — and this report "
        f"prints the true numbers, including the {s['claims_fail']} the draft got wrong.",
        styles["sub"]))
    story.append(Spacer(1, 3 * mm))

    honesty = Table([[Paragraph(
        "<b>SAMPLE data — read this first.</b> Jhelum Store is a fictional shop; "
        f"the {t['sale_lines']} sale lines were generated in this repo (seed 31) and are labelled "
        "SAMPLE throughout. The <b>method</b> is what is real: the draft was written "
        "by <font face=\"Helvetica-Bold\">src/draft_claims.py</font> in the confident "
        "style of an AI assistant, and every claim was re-checked by "
        "<font face=\"Helvetica-Bold\">src/validate_claims.py</font> against the "
        "database and independently against the raw files. A real client gets the "
        "same two steps run on their own sales export.",
        styles["box"])]], colWidths=[182 * mm])
    honesty.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.8, NAVY),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(honesty)

    story.append(Paragraph("Headline numbers — validated", styles["h"]))
    head_rows = [
        [Paragraph("<b>Net revenue</b>", styles["cell"]),
         Paragraph(money(t["net_revenue_pkr"]), styles["cellcb"]),
         Paragraph("<b>Orders</b>", styles["cell"]),
         Paragraph(f"{t['orders']:,}", styles["cellcb"])],
        [Paragraph("<b>Gross sales (after discount)</b>", styles["cell"]),
         Paragraph(money(t["gross_sales_pkr"]), styles["cellcb"]),
         Paragraph("<b>Sale lines / customers</b>", styles["cell"]),
         Paragraph(f"{t['sale_lines']:,} / {t['customers']:,}", styles["cellcb"])],
        [Paragraph("<b>Returns</b>", styles["cell"]),
         Paragraph(f"{money(t['returns_pkr'])} ({t['returns_rate_pct']:.2f}%)",
                   styles["cellcb"]),
         Paragraph("<b>Gross margin</b>", styles["cell"]),
         Paragraph(f"{t['gross_margin_pct']:.2f}%", styles["cellcb"])],
        [Paragraph("<b>Best month</b>", styles["cell"]),
         Paragraph(f"{month_name(s['best_month']['month'])} — "
                   f"{money(s['best_month']['net_revenue_pkr'])}", styles["cellcb"]),
         Paragraph("<b>Average order value</b>", styles["cell"]),
         Paragraph(money(t["avg_order_value_pkr"]), styles["cellcb"])],
    ]
    head = Table(head_rows, colWidths=[42 * mm, 49 * mm, 42 * mm, 49 * mm])
    head.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, LIGHT),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(head)

    story.append(Paragraph("The claims register — draft vs true", styles["h"]))
    reg_rows = [[Paragraph("<b>Claim</b>", styles["cell"]),
                 Paragraph("<b>Draft said</b>", styles["cellc"]),
                 Paragraph("<b>True value</b>", styles["cellc"]),
                 Paragraph("<b>Verdict</b>", styles["cellc"])]]
    for c in claims:
        reg_rows.append([
            Paragraph(f"<b>{c['claim_id']}</b> {c['topic']}", styles["cell"]),
            Paragraph(c["draft_text"], styles["cellc"]),
            Paragraph(c["true_text"], styles["cellc"]),
            Paragraph(f'<font color="{RAG_FONT[c["verdict"]].hexval()}">'
                      f"<b>{c['verdict']}</b></font>", styles["cellc"]),
        ])
    reg = Table(reg_rows, colWidths=[52 * mm, 42 * mm, 48 * mm, 40 * mm])
    reg_style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, LIGHT),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]
    for i, c in enumerate(claims, start=1):
        reg_style.append(("BACKGROUND", (3, i), (3, i), RAG_FILL[c["verdict"]]))
    reg.setStyle(TableStyle(reg_style))
    story.append(reg)
    story.append(Spacer(1, 2 * mm))
    failed = [c["claim_id"] for c in claims if c["verdict"] == "FAIL"]
    story.append(Paragraph(
        (f"The failures ({', '.join(failed)}) share one pattern: counting "
         "the wrong thing — list price instead of money kept, sale lines "
         "instead of revenue, the latest month instead of the best month, "
         "or an average for the wrong group. None is a rounding error; "
         "each changes what a manager would do next. Full corrections: "
         if failed else
         "No claim failed this run — every draft figure survived the "
         "check. Full register: ")
        + "<font face=\"Helvetica-Bold\">outputs/claims_register.md</font>.",
        styles["body"]))
    story.append(Image(str(ROOT / "outputs" / "claims_score.png"),
                       width=182 * mm, height=71 * mm))

    story.append(PageBreak())

    # ================= Page 2 =================
    story.append(Paragraph("The year in numbers", styles["h"]))
    m_rows = [[Paragraph("<b>Month</b>", styles["cell"]),
               Paragraph("<b>Orders</b>", styles["cellc"]),
               Paragraph("<b>Net revenue</b>", styles["cellc"]),
               Paragraph("<b>Margin</b>", styles["cellc"]),
               Paragraph("<b>Returns</b>", styles["cellc"]),
               Paragraph("<b>Repeat rate</b>", styles["cellc"])]]
    for m in s["monthly"]:
        m_rows.append([
            Paragraph(month_name(m["month"]), styles["cell"]),
            Paragraph(f"{m['orders']:,}", styles["cellc"]),
            Paragraph(money(m["net_revenue_pkr"]), styles["cellc"]),
            Paragraph(f"{m['gross_margin_pct']:.1f}%", styles["cellc"]),
            Paragraph(f"{m['returns_rate_pct']:.1f}%", styles["cellc"]),
            Paragraph(f"{m['repeat_rate_pct']:.0f}%", styles["cellc"]),
        ])
    m_rows.append([
        Paragraph(f"<b>{s['monthly'][-1]['month'][:4]} total</b>", styles["cellb"]),
        Paragraph(f"<b>{t['orders']:,}</b>", styles["cellcb"]),
        Paragraph(f"<b>{money(t['net_revenue_pkr'])}</b>", styles["cellcb"]),
        Paragraph(f"<b>{t['gross_margin_pct']:.1f}%</b>", styles["cellcb"]),
        Paragraph(f"<b>{t['returns_rate_pct']:.1f}%</b>", styles["cellcb"]),
        Paragraph("<b>—</b>", styles["cellcb"]),
    ])
    mtab = Table(m_rows, colWidths=[38 * mm, 24 * mm, 38 * mm, 26 * mm,
                                    26 * mm, 30 * mm])
    mtab.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, LIGHT),
        ("BACKGROUND", (0, len(m_rows) - 1), (-1, len(m_rows) - 1), LIGHT),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(mtab)
    story.append(Spacer(1, 2 * mm))
    story.append(Image(str(ROOT / "outputs" / "monthly_revenue.png"),
                       width=182 * mm, height=75 * mm))

    story.append(Paragraph("What the corrections change", styles["h"]))
    for line in s["narrative"]:
        story.append(Paragraph(f"•&nbsp;&nbsp;{line}", styles["body"]))
    ch_orders = s["channel"]["orders"]
    ch_rev = s["channel"]["revenue"]
    orders_leader = max(ch_orders, key=ch_orders.get)
    revenue_leader = max(ch_rev, key=ch_rev.get)
    story.append(Paragraph(
        f"•&nbsp;&nbsp;The channel story is subtler than the draft's "
        f"headline: {orders_leader} brings the most orders "
        f"({ch_orders[orders_leader]}), while {revenue_leader} brings "
        f"the most money ({money(ch_rev[revenue_leader])}). Growing "
        f"{orders_leader} means growing its basket, not just its "
        f"order count.",
        styles["body"]))

    story.append(Paragraph("Method — how every number was checked", styles["h"]))
    story.append(Paragraph(
        "Sale lines were loaded into a SQLite star schema "
        "(<font face=\"Helvetica-Bold\">data/schema.sql</font>, "
        "<font face=\"Helvetica-Bold\">src/load_data.py</font>); the KPI table and the "
        "category mix come from SQL (<font face=\"Helvetica-Bold\">sql/01–04</font>); "
        "each claim's true value was computed twice — once from the database via "
        "<font face=\"Helvetica-Bold\">sql/05_claims_truth.sql</font> and once from the "
        "raw CSVs in plain Python — and the two must agree before any verdict is given. "
        "The workbook's verdicts are live formulas, recalculated in LibreOffice, and "
        "<font face=\"Helvetica-Bold\">src/checks.py</font> re-runs the whole proof. "
        "Reproduce it: <font face=\"Helvetica-Bold\">pip install -r requirements.txt</font> "
        "then run the scripts in <font face=\"Helvetica-Bold\">src/</font> in order "
        "(generate → load → draft → validate → charts → workbook → report → checks). "
        "Limits: one fictional shop, one year, no cost data beyond unit cost — a real "
        "pack runs the same steps on the client's own export.",
        styles["body"]))
    story.append(Paragraph(
        "Jhelum Store (SAMPLE) · AI-Assisted Data Analysis Pack · P31 · "
        "github.com/mhkh-stock/p31-ai-assisted-data-analysis-pack",
        styles["foot"]))

    doc = SimpleDocTemplate(str(OUT), pagesize=A4,
                            leftMargin=14 * mm, rightMargin=14 * mm,
                            topMargin=12 * mm, bottomMargin=12 * mm,
                            title="AI-Assisted Data Analysis — Jhelum Store, 2026 (SAMPLE)",
                            author="Muhammad Hashir")
    doc.build(story)
    print(f"report -> {OUT.name}")


if __name__ == "__main__":
    main()

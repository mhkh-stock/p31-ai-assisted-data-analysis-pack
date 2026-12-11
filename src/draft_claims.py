"""P31 — the "AI draft": ten confident analysis claims about Jhelum Store.

This script PLAYS the role of an AI assistant handed the sales file:
it writes ten claims in the confident style an AI draft would use.
It is honest about what it is: the output file is labelled UNVERIFIED,
and four of the ten claims are WRONG — each one made through a
plausible-looking mistake a fast AI draft really makes:

  C1  uses the LIST total (qty x price, no discount, no returns)
      as "net revenue" — it never subtracts anything.
  C3  calls the category with the MOST SALE LINES the "top
      category", as if lines were money.
  C4  recency bias: assumes the latest month is the
      best month, without checking.
  C6  quotes the OVERALL average line value as the average for
      discounted lines, as if discounts lifted basket value.

The other six claims are computed correctly — a real draft is a
mix, not all wrong, and that is exactly why every claim must be
checked instead of believed. src/validate_claims.py does the
checking; nothing in this file's output is a finding until it
passes there.

Usage:  python3 src/draft_claims.py   -> outputs/draft_claims.json
        + outputs/draft_claims.md (both labelled UNVERIFIED)
"""
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "jhelum.db"
OUT_JSON = ROOT / "outputs" / "draft_claims.json"
OUT_MD = ROOT / "outputs" / "draft_claims.md"


def money(n):
    return f"PKR {n:,.0f}"


def main():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    q = lambda sql, *a: conn.execute(sql, a).fetchone()

    list_total = q("SELECT SUM(list_amount_pkr) FROM fact_sales")[0]
    gross = q("SELECT SUM(line_amount_pkr) FROM fact_sales")[0]
    net = q("SELECT SUM(line_amount_pkr) FROM fact_sales WHERE returned = 0")[0]
    months = [r[0] for r in conn.execute(
        "SELECT month FROM monthly_kpi ORDER BY month")]
    split = months[len(months) // 2 - 1] if len(months) > 1 else months[0]
    first_month, latest_month = months[0], months[-1]
    month_names = ["January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November",
                   "December"]
    def mname(ym):
        return f"{month_names[int(ym[5:]) - 1]} {ym[:4]}"
    h1 = q("SELECT SUM(net_revenue_pkr) FROM monthly_kpi WHERE month <= ?",
           split)[0]
    h2 = q("SELECT SUM(net_revenue_pkr) FROM monthly_kpi WHERE month > ?",
           split)[0]
    growth = 100.0 * (h2 - h1) / h1
    top_lines = q("""SELECT p.category FROM fact_sales f
                     JOIN dim_product p ON p.product_key = f.product_key
                     GROUP BY p.category ORDER BY COUNT(*) DESC LIMIT 1""")[0]
    channel_orders = [(r[0], r[1]) for r in conn.execute(
        """SELECT channel, COUNT(DISTINCT order_id) FROM fact_sales
           GROUP BY channel ORDER BY COUNT(DISTINCT order_id) DESC""")]
    top_channel, top_channel_orders = channel_orders[0]
    other_channels = ", ".join(f"{n} in {c}" for c, n in channel_orders[1:])
    overall_avg = q("SELECT AVG(line_amount_pkr) FROM fact_sales")[0]
    weekday_share = q("""SELECT 100.0 * SUM(CASE WHEN returned = 0
                            THEN line_amount_pkr ELSE 0 END)
                         / (SELECT SUM(line_amount_pkr) FROM fact_sales
                            WHERE returned = 0)
                         FROM fact_sales
                         WHERE strftime('%w', sale_date) NOT IN ('0', '6')""")[0]
    returns_rate = q("""SELECT 100.0 * SUM(CASE WHEN returned = 1
                            THEN line_amount_pkr ELSE 0 END)
                         / SUM(line_amount_pkr) FROM fact_sales""")[0]
    top_margin = q("""SELECT p.category FROM fact_sales f
                      JOIN dim_product p ON p.product_key = f.product_key
                      WHERE f.returned = 0 GROUP BY p.category
                      ORDER BY SUM(f.gross_profit_pkr) / SUM(f.line_amount_pkr)
                      DESC LIMIT 1""")[0]
    top_margin_pct = q("""SELECT 100.0 * SUM(f.gross_profit_pkr)
                          / SUM(f.line_amount_pkr) FROM fact_sales f
                          JOIN dim_product p ON p.product_key = f.product_key
                          WHERE f.returned = 0 AND p.category = ?""",
                       top_margin)[0]
    rep_first = q("SELECT repeat_rate_pct FROM monthly_kpi WHERE month=?",
                  first_month)[0]
    rep_last = q("SELECT repeat_rate_pct FROM monthly_kpi WHERE month=?",
                 latest_month)[0]
    conn.close()

    claims = [
        {"id": "C1", "topic": f"Total net revenue {latest_month[:4]}",
         "claim": f"Jhelum Store made {money(list_total)} in net revenue in {latest_month[:4]}.",
         "draft_value": round(list_total, 2), "draft_text": money(list_total),
         "unit": "PKR", "kind": "numeric",
         "mistake": "List total used as net revenue: discounts and returns never subtracted."},
        {"id": "C2", "topic": "Second-half growth",
         "claim": f"Revenue {'grew' if growth >= 0 else 'fell'} {abs(growth):.1f}% in the second half of {latest_month[:4]} versus the first half.",
         "draft_value": round(growth, 2), "draft_text": f"{growth:+.1f}%",
         "unit": "percent", "kind": "numeric",
         "mistake": ""},
        {"id": "C3", "topic": "Top category",
         "claim": f"{top_lines} is the shop's top category.",
         "draft_value": top_lines, "draft_text": top_lines,
         "unit": "category", "kind": "text",
         "mistake": "Top by sale-line count presented as top by revenue."},
        {"id": "C4", "topic": "Best month",
         "claim": f"{mname(latest_month)} was the shop's best month.",
         "draft_value": latest_month, "draft_text": mname(latest_month),
         "unit": "month", "kind": "text",
         "mistake": "Recency bias: latest month assumed best, never checked."},
        {"id": "C5", "topic": "Biggest channel",
         "claim": f"{top_channel} is the shop's biggest channel — {top_channel_orders} orders"
                  + (f" against {other_channels}." if other_channels else "."),
         "draft_value": top_channel, "draft_text": f"{top_channel} (by orders)",
         "unit": "channel", "kind": "text",
         "mistake": ""},
        {"id": "C6", "topic": "Discount effect",
         "claim": f"Discounted lines are worth more on average than full-price lines — about {money(overall_avg)} per line.",
         "draft_value": round(overall_avg, 2), "draft_text": money(overall_avg),
         "unit": "PKR", "kind": "numeric",
         "mistake": "Overall average line value quoted as the discounted-lines average."},
        {"id": "C7", "topic": "Weekday vs weekend",
         "claim": f"{'Most' if weekday_share >= 50 else 'Under half of'} revenue comes on weekdays — about {weekday_share:.0f}% of the year's net revenue.",
         "draft_value": round(weekday_share, 1), "draft_text": f"{weekday_share:.1f}%",
         "unit": "percent", "kind": "numeric",
         "mistake": ""},
        {"id": "C8", "topic": "Returns rate",
         "claim": f"Returns are under control at {returns_rate:.1f}% of gross sales — below 5%.",
         "draft_value": round(returns_rate, 2), "draft_text": f"{returns_rate:.1f}%",
         "unit": "percent", "kind": "numeric",
         "mistake": ""},
        {"id": "C9", "topic": "Highest-margin category",
         "claim": f"{top_margin} has the highest gross margin of any category, at {top_margin_pct:.1f}%.",
         "draft_value": round(top_margin_pct, 2), "draft_text": f"{top_margin_pct:.1f}%",
         "unit": "percent", "kind": "numeric",
         "mistake": ""},
        {"id": "C10", "topic": "Repeat customers",
         "claim": f"Repeat customers {'grew' if rep_last >= rep_first else 'shrank'} through the year — the repeat rate {'rose' if rep_last >= rep_first else 'fell'} from {rep_first:.0f}% in {mname(first_month)} to {rep_last:.0f}% in {mname(latest_month)}.",
         "draft_value": round(rep_last, 2), "draft_text": f"{rep_last:.1f}% ({mname(latest_month).split()[0][:3]})",
         "unit": "percent", "kind": "numeric",
         "mistake": ""},
    ]

    doc = {
        "status": "UNVERIFIED AI DRAFT — do not quote, do not act on. "
                  "Every claim is re-checked in src/validate_claims.py.",
        "shop": "Jhelum Store (SAMPLE)",
        "year": int(latest_month[:4]),
        "claims": claims,
    }
    OUT_JSON.write_text(json.dumps(doc, indent=2))
    lines = ["# AI Draft — UNVERIFIED (Jhelum Store, 2026)",
             "",
             "> **Do not quote, do not act on.** This is the machine-drafted",
             "> first pass, written by `src/draft_claims.py` in the confident",
             "> style of an AI assistant. Every claim below is re-checked",
             "> against the database in `src/validate_claims.py`, and the",
             "> verdicts live in `outputs/claims_register.md`.",
             ""]
    for c in claims:
        lines.append(f"## {c['id']} — {c['topic']}")
        lines.append("")
        lines.append(c["claim"])
        lines.append("")
    OUT_MD.write_text("\n".join(lines))
    print(f"drafted {len(claims)} claims -> {OUT_JSON.name}, {OUT_MD.name} "
          "(UNVERIFIED)")


if __name__ == "__main__":
    main()

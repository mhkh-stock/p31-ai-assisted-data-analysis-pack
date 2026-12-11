"""P31 — build the 3 preview charts (matplotlib renders).

Every number comes from outputs/summary.json (which comes from the
validated database) — nothing is typed here.

  monthly_revenue.png — net revenue by month, best month highlighted
  category_mix.png    — annual net-revenue share by category (donut)
  claims_score.png    — draft vs true for the two money claims the
                        draft got wrong (C1 revenue, C6 discount)

Usage:  python3 src/build_charts.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"

NAVY = "#1F3864"
TEAL = "#1F7A6D"
GREEN = "#1F7A3A"
RED = "#B3261E"
AMBER = "#C77D00"
GREY = "#6B7280"
LIGHT = "#E8EDF3"
CAT_COLORS = {"Electronics": "#1F3864", "Home & Kitchen": "#2E86AB",
              "Groceries": "#1F7A3A", "Clothing": "#C77D00",
              "Beauty & Care": "#7C3AED"}

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                     "axes.edgecolor": GREY, "axes.labelcolor": "#222222",
                     "xtick.color": "#222222", "ytick.color": "#222222"})


def pkr_millions(x, _pos=None):
    return f"{x / 1e6:.1f}M"


def main():
    s = json.loads((OUT / "summary.json").read_text())
    months = [m["month"][5:] for m in s["monthly"]]
    rev = [m["net_revenue_pkr"] for m in s["monthly"]]
    best_i = rev.index(max(rev))

    # ---- 1. monthly revenue ----
    fig, ax = plt.subplots(figsize=(8.2, 3.4))
    colors = [TEAL if i == best_i else NAVY for i in range(len(rev))]
    ax.bar(months, rev, color=colors, width=0.68)
    month_names = ["January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November",
                   "December"]
    best_name = month_names[int(s["monthly"][best_i]["month"][5:]) - 1]
    latest_name = month_names[int(s["monthly"][-1]["month"][5:]) - 1]
    title = (f"Net revenue by month — {best_name} is the best month"
             + ("" if best_i == len(rev) - 1 else f", not {latest_name}"))
    ax.set_title(title,
                 fontsize=11, color=NAVY, weight="bold", loc="left")
    ax.yaxis.set_major_formatter(FuncFormatter(pkr_millions))
    ax.set_ylabel("Net revenue (PKR)")
    ax.grid(axis="y", color=LIGHT, linewidth=0.8)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.annotate(f"Best: PKR {max(rev):,.0f}",
                xy=(best_i, max(rev)), xytext=(best_i + 1.6, max(rev) * 0.97),
                fontsize=9, color=TEAL, weight="bold",
                arrowprops=dict(arrowstyle="->", color=TEAL))
    fig.tight_layout()
    fig.savefig(OUT / "monthly_revenue.png", dpi=150)
    plt.close(fig)

    # ---- 2. category mix donut ----
    cats = s["category_annual"]
    labels = [c["category"] for c in cats]
    vals = [c["net_revenue_pkr"] for c in cats]
    total = sum(vals)
    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    wedges, _, autotexts = ax.pie(
        vals, colors=[CAT_COLORS.get(c, [NAVY, TEAL, GREEN, AMBER, RED, GREY][i % 6])
                for i, c in enumerate(labels)],
        autopct=lambda p: f"{p:.1f}%" if p >= 5 else "",
        startangle=90, counterclock=False,
        wedgeprops=dict(width=0.42, edgecolor="white", linewidth=2),
        pctdistance=0.82, textprops=dict(fontsize=9, color="white",
                                         weight="bold"))
    ax.legend(wedges, [f"{c} — PKR {v:,.0f}" for c, v in zip(labels, vals)],
              loc="center left", bbox_to_anchor=(1.02, 0.5), fontsize=8.5,
              frameon=False)
    ax.set_title("Net revenue share by category",
                 fontsize=11, color=NAVY, weight="bold", loc="left")
    ax.text(0, 0, f"PKR\n{total / 1e6:.2f}M", ha="center", va="center",
            fontsize=10, color=NAVY, weight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "category_mix.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # ---- 3. what the validation caught: draft vs true ----
    claims = {c["claim_id"]: c for c in s["claims"]}
    c1 = claims["C1"]
    c6 = claims["C6"]
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.2))
    ax = axes[0]
    ax.bar(["Draft claimed", "True value"],
           [c1["draft_value"], c1["true_value"]],
           color=[RED, GREEN], width=0.55)
    ax.set_title(f"C1 — Total net revenue {s['year']}", fontsize=10, color=NAVY,
                 weight="bold", loc="left")
    ax.yaxis.set_major_formatter(FuncFormatter(pkr_millions))
    ax.set_ylabel("PKR")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.grid(axis="y", color=LIGHT, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.text(0, c1["draft_value"] * 1.02, f"PKR {c1['draft_value']:,.0f}",
            ha="center", fontsize=8.5, color=RED)
    ax.text(1, c1["true_value"] * 1.02, f"PKR {c1['true_value']:,.0f}",
            ha="center", fontsize=8.5, color=GREEN)
    ax = axes[1]
    ax.bar(["Draft claimed", "True value"],
           [c6["draft_value"], c6["true_value"]],
           color=[RED, GREEN], width=0.55)
    ax.set_title("C6 — Avg discounted line value", fontsize=10, color=NAVY,
                 weight="bold", loc="left")
    ax.yaxis.set_major_formatter(lambda x, _: f"PKR {x:,.0f}")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.grid(axis="y", color=LIGHT, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.text(0, c6["draft_value"] * 1.03, f"PKR {c6['draft_value']:,.0f}",
            ha="center", fontsize=8.5, color=RED)
    ax.text(1, c6["true_value"] * 1.03, f"PKR {c6['true_value']:,.0f}",
            ha="center", fontsize=8.5, color=GREEN)
    fig.suptitle("What the validation caught — draft vs true",
                 fontsize=11, color=NAVY, weight="bold", x=0.02, ha="left")
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig(OUT / "claims_score.png", dpi=150)
    plt.close(fig)

    print("charts -> monthly_revenue.png, category_mix.png, claims_score.png")


if __name__ == "__main__":
    main()

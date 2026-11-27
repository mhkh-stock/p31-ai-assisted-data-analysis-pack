"""P31 — generate the SAMPLE data for Jhelum Store, a fictional retailer.

The pack answers one question for the client: "AI speed, with numbers
I can trust." The data is synthetic, generated here with a fixed seed
— a fictional shop, not a real client's books. What is real is the
method: an AI-style draft (src/draft_claims.py) makes confident claims
about the year, and src/validate_claims.py re-checks every one of them
against the loaded database. Four of the draft's ten claims are wrong
by design — the correction is the product.

Outputs (data/raw/):
  daily_sales.csv      — one row per sale line, Jan–Dec 2026 (~700 lines)
  monthly_prior_year.csv — 2025 monthly totals, so YoY is computed,
                        not typed (SAMPLE, same generator)
  data_manifest.json   — counts + the plan, so the checks can prove
                        the pack, not trust it

Design:
  * 12 months, Jan–Dec 2026. Planned monthly revenue is the shop's
    plan (Eid bump in March, wedding-season peak in November).
    Each month is closed when its net revenue reaches planned x
    demand multiplier, so the shape is earned from the lines, not
    hand-typed. March is the year's best month by design (450k plan
    x 1.10), December is strong but not best — the draft's recency
    bias ("December is the best month") is one of the planted errors.
  * Channels: Online takes ~55% of orders but small baskets
    (groceries-heavy); the Store takes ~45% of orders and most of
    the big-ticket Electronics. So Online wins on order count and
    the Store wins on revenue — the draft's "Online is the biggest
    channel" is true on orders and wrong on money, and the register
    says so plainly.
  * Discounts: 5% or 10% off, mostly on Groceries lines (30% of
    them) and rarely elsewhere (5%). Discounted lines are cheap
    lines — the draft's claim that discounts lift average line
    value is one of the planted errors.
  * Returns: ~4% of lines are returned in full; net revenue =
    gross after discount - returns.
  * Gross margin: cost = price x (1 - category margin), margin
    differs by category (Groceries 16% ... Clothing 36%).

Seed 31, deterministic: re-running regenerates byte-identical files.
Usage:  python3 src/generate_data.py
"""
import csv
import json
import random
from calendar import monthrange
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SEED = 31

# ---- the management plan (set before the year's sales) ----
# month: (planned revenue PKR, demand multiplier vs plan)
PLAN = {
    1: (330_000, 0.97), 2: (310_000, 1.05), 3: (450_000, 1.10),
    4: (340_000, 0.94), 5: (400_000, 1.02), 6: (310_000, 0.93),
    7: (330_000, 1.00), 8: (340_000, 0.98), 9: (320_000, 0.95),
    10: (370_000, 1.05), 11: (420_000, 1.05), 12: (400_000, 1.02),
}
RETURN_RATE = 0.04
CHANNELS = ["Online", "Online", "Online", "Online", "Online", "Online",
            "Online", "Online", "Online", "Online", "Online",
            "Store", "Store", "Store", "Store", "Store", "Store",
            "Store", "Store", "Store"]  # ~55% Online, ~45% Store

PRODUCTS = [
    # (product, category, base price PKR, margin, qty range)
    ("Basmati Rice 5kg", "Groceries", 1450, 0.16, (1, 4)),
    ("Cooking Oil 5L", "Groceries", 2850, 0.16, (1, 3)),
    ("Sugar 5kg", "Groceries", 620, 0.16, (1, 4)),
    ("Tea 900g", "Groceries", 1150, 0.16, (1, 3)),
    ("Atta 10kg", "Groceries", 980, 0.16, (1, 3)),
    ("Ghee 5kg", "Groceries", 2650, 0.16, (1, 2)),
    ("LED TV 32in", "Electronics", 42000, 0.20, (1, 1)),
    ("Ceiling Fan", "Electronics", 8500, 0.20, (1, 2)),
    ("Air Cooler", "Electronics", 24500, 0.20, (1, 1)),
    ("LED Bulb 9W", "Electronics", 450, 0.20, (1, 4)),
    ("Electric Iron", "Electronics", 3800, 0.20, (1, 2)),
    ("Electric Kettle 1.7L", "Electronics", 2900, 0.20, (1, 2)),
    ("Dinner Set 24pc", "Home & Kitchen", 9800, 0.28, (1, 2)),
    ("Non-stick Cookware Set", "Home & Kitchen", 7400, 0.28, (1, 2)),
    ("Bed Sheet Double", "Home & Kitchen", 2600, 0.28, (1, 2)),
    ("Curtains Pair", "Home & Kitchen", 3900, 0.28, (1, 2)),
    ("Dinner Plates Set", "Home & Kitchen", 4200, 0.28, (1, 2)),
    ("Men Kurta", "Clothing", 2850, 0.36, (1, 2)),
    ("Lawn 3pc Suit", "Clothing", 4600, 0.36, (1, 2)),
    ("Shawl", "Clothing", 1900, 0.36, (1, 2)),
    ("Kids Frock", "Clothing", 1650, 0.36, (1, 2)),
    ("Shampoo 650ml", "Beauty & Care", 950, 0.34, (1, 3)),
    ("Face Wash", "Beauty & Care", 720, 0.34, (1, 3)),
    ("Body Lotion", "Beauty & Care", 1150, 0.34, (1, 3)),
    ("Soap Pack of 4", "Beauty & Care", 640, 0.34, (1, 3)),
]
# Category weights depend on channel: Online baskets are groceries-heavy,
# Store baskets carry the big-ticket Electronics.
CATEGORY_WEIGHT = {
    "Online": {"Groceries": 0.55, "Electronics": 0.08, "Home & Kitchen": 0.15,
               "Clothing": 0.12, "Beauty & Care": 0.10},
    "Store": {"Groceries": 0.25, "Electronics": 0.22, "Home & Kitchen": 0.22,
              "Clothing": 0.18, "Beauty & Care": 0.13},
}
# Discount chance by category (Groceries get discounted often, the rest rarely)
DISCOUNT_CHANCE = {"Groceries": 0.30, "Electronics": 0.05,
                   "Home & Kitchen": 0.05, "Clothing": 0.05,
                   "Beauty & Care": 0.05}

FIRST = ["Ahmed", "Bilal", "Usman", "Ali", "Hassan", "Fatima", "Ayesha",
         "Zainab", "Omar", "Sana", "Imran", "Nadia", "Tariq", "Maryam",
         "Shahid", "Hina", "Kamran", "Rabia", "Faisal", "Mehwish"]
LAST = ["Khan", "Malik", "Sheikh", "Butt", "Chaudhry", "Raza", "Ahmed",
        "Hussain", "Qureshi", "Siddiqui", "Iqbal", "Anwar", "Gill",
        "Rana", "Baig", "Mirza"]


def pick_product(rng, channel):
    weights = CATEGORY_WEIGHT[channel]
    cats = list(weights)
    cat = rng.choices(cats, weights=[weights[c] for c in cats])[0]
    pool = [p for p in PRODUCTS if p[1] == cat]
    return rng.choice(pool)


def main():
    rng = random.Random(SEED)
    RAW.mkdir(parents=True, exist_ok=True)

    customers = [f"CUST-{i:03d}" for i in range(1, 501)]
    unseen = customers[:]
    rng.shuffle(unseen)
    seen = []
    lines = []
    order_seq = 0

    def make_order(order_date):
        """One order (1-3 lines) on a given date. Returns (lines, net)."""
        nonlocal order_seq
        order_seq += 1
        order_id = f"ORD-{order_date.strftime('%Y%m%d')}-{order_seq:04d}"
        if unseen and rng.random() < 0.30:
            cust = unseen.pop()
            seen.append(cust)
        else:
            cust = rng.choice(seen) if seen else unseen.pop()
            if cust not in seen:
                seen.append(cust)
        channel = rng.choice(CHANNELS)
        n_lines = 1 if rng.random() < 0.45 else (2 if rng.random() < 0.75 else 3)
        order_lines, order_net = [], 0.0
        for _ in range(n_lines):
            name, cat, price, margin, (qlo, qhi) = pick_product(rng, channel)
            qty = rng.randint(qlo, qhi)
            unit_price = round(price * rng.uniform(0.92, 1.10))
            unit_cost = round(unit_price * (1 - margin)
                              * rng.uniform(0.98, 1.02), 2)
            discount_pct = 0
            if rng.random() < DISCOUNT_CHANCE[cat]:
                discount_pct = rng.choice([5, 10])
            amount = round(qty * unit_price * (1 - discount_pct / 100), 2)
            returned = 1 if rng.random() < RETURN_RATE else 0
            order_lines.append({
                "order_id": order_id,
                "sale_date": order_date.isoformat(),
                "customer_id": cust,
                "customer_type": "",  # filled in after the loop
                "channel": channel,
                "product": name,
                "category": cat,
                "qty": qty,
                "unit_price_pkr": unit_price,
                "unit_cost_pkr": unit_cost,
                "discount_pct": discount_pct,
                "line_amount_pkr": amount,
                "returned": returned,
            })
            if not returned:
                order_net += amount
        return order_lines, order_net

    # ---- month by month: keep taking orders on random days until the
    # month's net revenue reaches planned x demand multiplier. ----
    for month in range(1, 13):
        planned, mult = PLAN[month]
        days = monthrange(2026, month)[1]
        month_net_target = planned * mult
        cum_net = 0.0
        guard = 0
        while cum_net < month_net_target and guard < 400:
            guard += 1
            order_lines, order_net = make_order(
                date(2026, month, rng.randint(1, days)))
            lines.extend(order_lines)
            cum_net += order_net
    lines.sort(key=lambda l: (l["sale_date"], l["order_id"]))

    # recompute customer_type honestly: a customer's FIRST order is new,
    # every later order is repeat.
    first_order = {}
    for ln in lines:
        if ln["customer_id"] not in first_order:
            first_order[ln["customer_id"]] = ln["order_id"]
    for ln in lines:
        ln["customer_type"] = ("new" if first_order[ln["customer_id"]] == ln["order_id"]
                               else "repeat")

    with open(RAW / "daily_sales.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lines[0]))
        w.writeheader()
        w.writerows(lines)

    # ---- prior year (2025): monthly totals, same generator, so YoY is
    # computed from data — 2025 ran ~14% below the 2026 plan. ----
    prior = []
    for month in range(1, 13):
        planned, _ = PLAN[month]
        rev = round(planned * 0.86 * rng.uniform(0.94, 1.06))
        prior.append({
            "month": f"2025-{month:02d}",
            "revenue_pkr": rev,
            "orders": round(rev / 9500),
            "new_customers": round(30 * rng.uniform(0.8, 1.1)),
        })
    with open(RAW / "monthly_prior_year.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(prior[0]))
        w.writeheader()
        w.writerows(prior)

    # ---- manifest ----
    list_total = sum(l["qty"] * l["unit_price_pkr"] for l in lines)
    discounts = sum(l["qty"] * l["unit_price_pkr"] * l["discount_pct"] / 100
                    for l in lines)
    gross = sum(l["line_amount_pkr"] for l in lines)
    ret = sum(l["line_amount_pkr"] for l in lines if l["returned"])
    manifest = {
        "seed": SEED,
        "scenario": "Jhelum Store — fictional retailer, Jan–Dec 2026 (SAMPLE)",
        "plan": {f"2026-{m:02d}": {"planned_revenue_pkr": p, "demand_multiplier": d}
                 for m, (p, d) in PLAN.items()},
        "totals": {
            "sale_lines": len(lines),
            "orders": len({l["order_id"] for l in lines}),
            "customers_seen": len(first_order),
            "list_total_pkr": round(list_total, 2),
            "discounts_pkr": round(discounts, 2),
            "gross_sales_pkr": round(gross, 2),
            "returns_pkr": round(ret, 2),
            "net_revenue_pkr": round(gross - ret, 2),
            "returned_lines": sum(l["returned"] for l in lines),
            "discounted_lines": sum(1 for l in lines if l["discount_pct"] > 0),
        },
    }
    with open(RAW / "data_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"sale lines: {len(lines)}, orders: {manifest['totals']['orders']}, "
          f"customers: {len(first_order)}")
    print(f"list PKR {list_total:,.2f} - discounts PKR {discounts:,.2f} "
          f"= gross PKR {gross:,.2f} - returns PKR {ret:,.2f} "
          f"= net PKR {gross - ret:,.2f}")


if __name__ == "__main__":
    main()

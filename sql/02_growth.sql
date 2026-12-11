-- P31 — 02_growth.sql: month-on-month and year-on-year growth, plus
-- the half-year comparison the AI draft claims about (claim C2).
-- Growth is always computed on NET revenue (after discount, after
-- returns) — the draft's revenue mistake (claim C1) is that it
-- uses the list total instead, so this file is also the check
-- that catches it. Run read-only against the loaded database.

-- MoM growth of net revenue, with the prior-year comparison.
SELECT
    k.month,
    k.net_revenue_pkr,
    LAG(k.net_revenue_pkr) OVER (ORDER BY k.month) AS prev_month_net_pkr,
    ROUND(100.0 * (k.net_revenue_pkr
                   - LAG(k.net_revenue_pkr) OVER (ORDER BY k.month))
          / NULLIF(LAG(k.net_revenue_pkr) OVER (ORDER BY k.month), 0), 1)
        AS mom_growth_pct,
    p.revenue_pkr AS prior_year_revenue_pkr,
    ROUND(100.0 * (k.net_revenue_pkr - p.revenue_pkr)
          / NULLIF(p.revenue_pkr, 0), 1) AS yoy_growth_pct
FROM monthly_kpi k
LEFT JOIN monthly_prior_year p
    ON p.month = printf('%04d-%s', CAST(substr(k.month, 1, 4) AS INTEGER) - 1,
                        substr(k.month, 6, 2))
ORDER BY k.month;

-- Half-year comparison (claim C2): H2 vs H1 on net revenue.
SELECT
    'H1' AS half,
    SUM(net_revenue_pkr) AS net_revenue_pkr,
    SUM(orders) AS orders
FROM monthly_kpi WHERE month <= (SELECT month FROM monthly_kpi
    ORDER BY month LIMIT 1 OFFSET (SELECT MAX(COUNT(*) / 2 - 1, 0)
                                   FROM monthly_kpi))
UNION ALL
SELECT
    'H2',
    SUM(net_revenue_pkr),
    SUM(orders)
FROM monthly_kpi WHERE month > (SELECT month FROM monthly_kpi
    ORDER BY month LIMIT 1 OFFSET (SELECT MAX(COUNT(*) / 2 - 1, 0)
                                   FROM monthly_kpi));

-- P31 — 03_channel_discount.sql: channel performance and the
-- discount effect — the two questions the AI draft gets half-right
-- (claims C5 and C6). Run read-only against the loaded database.
-- Channel truth: count ORDERS for "which channel brings more
-- customers" and sum NET revenue for "which channel brings more
-- money" — they are different answers here, and the draft only
-- asks the first one. Discount truth: compare the average line
-- value of discounted lines against full-price lines, on the
-- amount actually paid (line_amount_pkr), not the list price.

-- Channel: orders, lines, net revenue, average order value.
SELECT
    channel,
    COUNT(DISTINCT order_id) AS orders,
    COUNT(*) AS sale_lines,
    ROUND(SUM(CASE WHEN returned = 0 THEN line_amount_pkr ELSE 0 END), 2)
        AS net_revenue_pkr,
    ROUND(SUM(CASE WHEN returned = 0 THEN line_amount_pkr ELSE 0 END)
          / NULLIF(COUNT(DISTINCT order_id), 0), 2)
        AS avg_order_value_pkr
FROM fact_sales
GROUP BY channel
ORDER BY net_revenue_pkr DESC;

-- Discount effect: average line value, discounted vs full-price,
-- on the amount paid — plus what the discounts cost in total.
SELECT
    CASE WHEN discount_pct > 0 THEN 'discounted' ELSE 'full-price' END
        AS line_type,
    COUNT(*) AS sale_lines,
    ROUND(AVG(line_amount_pkr), 2) AS avg_line_value_pkr,
    ROUND(SUM(discount_amount_pkr), 2) AS discounts_given_pkr
FROM fact_sales
GROUP BY line_type
ORDER BY line_type;

-- Weekend vs weekday: revenue share by day type (claim C7).
-- SQLite has no WEEKDAY function; strftime('%w') gives 0=Sunday.
SELECT
    CASE WHEN strftime('%w', sale_date) IN ('0', '6')
         THEN 'weekend' ELSE 'weekday' END AS day_type,
    COUNT(DISTINCT order_id) AS orders,
    ROUND(SUM(CASE WHEN returned = 0 THEN line_amount_pkr ELSE 0 END), 2)
        AS net_revenue_pkr,
    ROUND(100.0 * SUM(CASE WHEN returned = 0 THEN line_amount_pkr ELSE 0 END)
          / (SELECT SUM(CASE WHEN returned = 0 THEN line_amount_pkr ELSE 0 END)
             FROM fact_sales), 1) AS revenue_share_pct
FROM fact_sales
GROUP BY day_type
ORDER BY day_type;

-- P31 — 05_claims_truth.sql: the true value of every AI draft claim,
-- each recomputed from the database in one place. src/validate_claims.py
-- runs these queries AND recomputes the same numbers independently
-- from the raw CSVs in Python — the two must agree, or the check fails.
-- Run read-only against the loaded database.

-- C1 — total net revenue for the year in the file (draft uses the list total instead).
SELECT 'C1' AS claim_id,
       ROUND(SUM(CASE WHEN returned = 0 THEN line_amount_pkr ELSE 0 END), 2)
           AS true_value,
       ROUND(SUM(list_amount_pkr), 2) AS draft_mistake_value
FROM fact_sales;

-- C2 — H2 vs H1 net-revenue growth, percent.
SELECT 'C2' AS claim_id,
       ROUND(100.0 * (SUM(CASE WHEN month > (SELECT month FROM monthly_kpi ORDER BY month LIMIT 1 OFFSET (SELECT MAX(COUNT(*) / 2 - 1, 0) FROM monthly_kpi)) THEN
           CASE WHEN returned = 0 THEN line_amount_pkr ELSE 0 END ELSE 0 END)
         - SUM(CASE WHEN month <= (SELECT month FROM monthly_kpi ORDER BY month LIMIT 1 OFFSET (SELECT MAX(COUNT(*) / 2 - 1, 0) FROM monthly_kpi)) THEN
           CASE WHEN returned = 0 THEN line_amount_pkr ELSE 0 END ELSE 0 END))
         / NULLIF(SUM(CASE WHEN month <= (SELECT month FROM monthly_kpi ORDER BY month LIMIT 1 OFFSET (SELECT MAX(COUNT(*) / 2 - 1, 0) FROM monthly_kpi)) THEN
           CASE WHEN returned = 0 THEN line_amount_pkr ELSE 0 END ELSE 0 END), 0), 2)
           AS true_value
FROM fact_sales;

-- C3 — top category by NET revenue, and by line count (the draft's mistake).
SELECT 'C3' AS claim_id,
       (SELECT p.category FROM fact_sales f
        JOIN dim_product p ON p.product_key = f.product_key
        WHERE f.returned = 0
        GROUP BY p.category
        ORDER BY SUM(f.line_amount_pkr) DESC LIMIT 1) AS true_value,
       (SELECT p.category FROM fact_sales f
        JOIN dim_product p ON p.product_key = f.product_key
        GROUP BY p.category
        ORDER BY COUNT(*) DESC LIMIT 1) AS draft_mistake_value;

-- C4 — best month by net revenue.
SELECT 'C4' AS claim_id,
       (SELECT month FROM monthly_kpi
        ORDER BY net_revenue_pkr DESC LIMIT 1) AS true_value;

-- C5 — channel with the most ORDERS, and with the most net revenue.
SELECT 'C5' AS claim_id,
       (SELECT channel FROM fact_sales
        GROUP BY channel ORDER BY COUNT(DISTINCT order_id) DESC LIMIT 1)
           AS true_value_orders,
       (SELECT channel FROM fact_sales
        WHERE returned = 0
        GROUP BY channel ORDER BY SUM(line_amount_pkr) DESC LIMIT 1)
           AS true_value_revenue;

-- C6 — average line value: discounted lines vs full-price lines.
SELECT 'C6' AS claim_id,
       ROUND(AVG(CASE WHEN discount_pct > 0 THEN line_amount_pkr END), 2)
           AS true_value_discounted,
       ROUND(AVG(CASE WHEN discount_pct = 0 THEN line_amount_pkr END), 2)
           AS true_value_fullprice,
       ROUND(AVG(line_amount_pkr), 2) AS draft_mistake_value
FROM fact_sales;

-- C7 — weekday share of net revenue, percent.
SELECT 'C7' AS claim_id,
       ROUND(100.0 * SUM(CASE WHEN strftime('%w', sale_date) NOT IN ('0', '6')
           AND returned = 0 THEN line_amount_pkr ELSE 0 END)
         / NULLIF(SUM(CASE WHEN returned = 0 THEN line_amount_pkr ELSE 0 END), 0), 1)
           AS true_value
FROM fact_sales;

-- C8 — returns rate: returns / gross sales (after discount), percent.
SELECT 'C8' AS claim_id,
       ROUND(100.0 * SUM(CASE WHEN returned = 1 THEN line_amount_pkr ELSE 0 END)
         / NULLIF(SUM(line_amount_pkr), 0), 2) AS true_value
FROM fact_sales;

-- C9 — category with the highest gross margin, percent.
SELECT 'C9' AS claim_id,
       (SELECT p.category FROM fact_sales f
        JOIN dim_product p ON p.product_key = f.product_key
        WHERE f.returned = 0
        GROUP BY p.category
        ORDER BY SUM(f.gross_profit_pkr) / SUM(f.line_amount_pkr) DESC
        LIMIT 1) AS true_value;

-- C10 — repeat rate, first month vs latest month, percent.
SELECT 'C10' AS claim_id,
       (SELECT repeat_rate_pct FROM monthly_kpi ORDER BY month LIMIT 1)
           AS true_value_jan,
       (SELECT repeat_rate_pct FROM monthly_kpi ORDER BY month DESC LIMIT 1)
           AS true_value_dec;

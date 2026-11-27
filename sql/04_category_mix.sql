-- P31 — 04_category_mix.sql: category mix by month and for the year.
-- Two different "top category" answers live here: by sale-line count
-- and by net revenue — the AI draft (claim C3) picks the first and
-- presents it as the second. Run after the staging load; rebuilds
-- category_monthly from scratch.

DROP TABLE IF EXISTS category_monthly;

CREATE TABLE category_monthly AS
SELECT
    substr(f.sale_date, 1, 7) AS month,
    p.category,
    COUNT(*) AS sale_lines,
    ROUND(SUM(CASE WHEN f.returned = 0 THEN f.line_amount_pkr ELSE 0 END), 2)
        AS net_revenue_pkr,
    ROUND(SUM(CASE WHEN f.returned = 0 THEN f.gross_profit_pkr ELSE 0 END), 2)
        AS gross_profit_pkr
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY month, p.category
ORDER BY month, net_revenue_pkr DESC;

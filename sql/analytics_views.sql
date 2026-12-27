CREATE OR REPLACE VIEW vw_fx_daily_metrics AS
WITH ranked_rates AS (
    SELECT
        rate_date,
        base,
        quote,
        rate,
        LAG(rate) OVER (
            PARTITION BY base, quote
            ORDER BY rate_date
        ) AS prev_rate,
        AVG(rate) OVER (
            PARTITION BY base, quote
            ORDER BY rate_date
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS rolling_7d_avg
    FROM fx_rates
)
SELECT
    rate_date,
    base,
    quote,
    rate,
    prev_rate,
    ROUND(((rate - prev_rate) / NULLIF(prev_rate, 0)) * 100, 4) AS daily_pct_change,
    ROUND(rolling_7d_avg, 6) AS rolling_7d_avg
FROM ranked_rates
ORDER BY rate_date DESC, quote;
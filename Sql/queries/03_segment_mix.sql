-- Revenue mix: AWS, advertising and retail (stores, seller services, subscriptions and other).
-- Amazon did not report advertising on its own for Q1 and Q2 2020, so those quarters are left out.
USE amazon_financial_intelligence;

WITH segments AS (
    SELECT Year, Qtr, Quarter, 'AWS' AS Segment, AWS_Revenue AS Revenue
    FROM amazon_quarterly WHERE Advertising IS NOT NULL
    UNION ALL
    SELECT Year, Qtr, Quarter, 'Ads', Advertising
    FROM amazon_quarterly WHERE Advertising IS NOT NULL
    UNION ALL
    SELECT Year, Qtr, Quarter, 'Retail', Total_Revenue - AWS_Revenue - Advertising
    FROM amazon_quarterly WHERE Advertising IS NOT NULL
),
mix AS (
    SELECT
        Year, Qtr, Quarter, Segment, Revenue,
        Revenue / SUM(Revenue) OVER (PARTITION BY Quarter) * 100 AS Share_Pct
    FROM segments
)
SELECT
    Quarter,
    Segment,
    Revenue AS Revenue_USD_Mn,
    ROUND(Share_Pct, 1) AS Share_Pct,
    ROUND(Share_Pct - LAG(Share_Pct, 4) OVER (PARTITION BY Segment ORDER BY Year, Qtr), 1)
        AS Share_Change_YoY_Pts
FROM mix
ORDER BY Quarter, Segment;

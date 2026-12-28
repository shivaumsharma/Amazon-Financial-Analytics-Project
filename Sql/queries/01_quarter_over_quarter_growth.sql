-- Quarter over quarter and year over year revenue growth for Amazon.
-- QoQ swings with the holiday season, so YoY sits next to it.
USE amazon_financial_intelligence;

WITH lagged AS (
    SELECT
        Quarter,
        Total_Revenue,
        LAG(Total_Revenue, 1) OVER (ORDER BY Year, Qtr) AS Prev_Quarter,
        LAG(Total_Revenue, 4) OVER (ORDER BY Year, Qtr) AS Same_Quarter_Last_Year
    FROM amazon_quarterly
)
SELECT
    Quarter,
    Total_Revenue AS Revenue_USD_Mn,
    ROUND((Total_Revenue / Prev_Quarter - 1) * 100, 1) AS QoQ_Growth_Pct,
    ROUND((Total_Revenue / Same_Quarter_Last_Year - 1) * 100, 1) AS YoY_Growth_Pct
FROM lagged
ORDER BY Quarter;

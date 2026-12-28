-- Rank the four companies in each quarter by revenue, revenue growth and net margin.
-- Growth uses each company's own currency, so exchange rates do not change the ranking.
-- Quarters are calendar quarters. Only quarters with growth for all four companies are shown.
USE amazon_financial_intelligence;

WITH company_quarters AS (
    SELECT 'Amazon' AS Company, Year, Qtr, Quarter,
           Total_Revenue AS Revenue_Local, Total_Revenue AS Revenue_USD_Mn, Net_Income AS Profit_Local
    FROM amazon_quarterly
    UNION ALL
    SELECT Company, Year, Qtr, Calendar_Quarter,
           Revenue_INR_Mn, Revenue_INR_Mn / FX_INR_Per_USD, Net_Income_INR_Mn
    FROM indian_quarterly
),
metrics AS (
    SELECT
        Company, Quarter, Revenue_USD_Mn,
        (Revenue_Local / LAG(Revenue_Local, 4) OVER (PARTITION BY Company ORDER BY Year, Qtr) - 1) * 100
            AS YoY_Growth_Pct,
        Profit_Local / Revenue_Local * 100 AS Net_Margin_Pct
    FROM company_quarters
),
complete AS (
    SELECT *, COUNT(YoY_Growth_Pct) OVER (PARTITION BY Quarter) AS Companies
    FROM metrics
)
SELECT
    Quarter,
    Company,
    ROUND(Revenue_USD_Mn, 0) AS Revenue_USD_Mn,
    RANK() OVER (PARTITION BY Quarter ORDER BY Revenue_USD_Mn DESC) AS Revenue_Rank,
    ROUND(YoY_Growth_Pct, 1) AS YoY_Growth_Pct,
    RANK() OVER (PARTITION BY Quarter ORDER BY YoY_Growth_Pct DESC) AS Growth_Rank,
    ROUND(Net_Margin_Pct, 1) AS Net_Margin_Pct,
    RANK() OVER (PARTITION BY Quarter ORDER BY Net_Margin_Pct DESC) AS Margin_Rank
FROM complete
WHERE Companies = 4
ORDER BY Quarter, Growth_Rank;

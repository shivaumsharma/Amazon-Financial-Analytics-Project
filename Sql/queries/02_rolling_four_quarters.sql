-- Rolling four quarter sums. The first three quarters are left out because their window is not full.
USE amazon_financial_intelligence;

WITH rolling AS (
    SELECT
        Quarter,
        SUM(Total_Revenue) OVER last_four AS Revenue_TTM,
        SUM(Operating_Income) OVER last_four AS Operating_Income_TTM,
        SUM(CFO - Capex) OVER last_four AS Free_Cash_Flow_TTM,
        COUNT(*) OVER last_four AS Quarters_In_Window
    FROM amazon_quarterly
    WINDOW last_four AS (ORDER BY Year, Qtr ROWS BETWEEN 3 PRECEDING AND CURRENT ROW)
)
SELECT
    Quarter,
    Revenue_TTM,
    Operating_Income_TTM,
    ROUND(Operating_Income_TTM / Revenue_TTM * 100, 1) AS Operating_Margin_TTM_Pct,
    Free_Cash_Flow_TTM
FROM rolling
WHERE Quarters_In_Window = 4
ORDER BY Quarter;

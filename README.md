# Amazon Financial Intelligence Platform

A data analytics project on Amazon from 2020 to 2024, compared with Zomato, Swiggy and Nykaa. It uses SQL, Python, Excel, Power BI and statistics. Every company number comes from a public filing or earnings release, listed in [`data/SOURCES.md`](data/SOURCES.md).

[Open the live demo](https://amazon-finance-demo.onrender.com). It can take a minute to wake up.

## What I found

1. **AWS earns most of the profit.** In 2024 it made 16.9% of Amazon's sales ($107.6 billion of $638.0 billion) but 58.1% of its operating income ($39.8 billion of $68.6 billion).
2. **Amazon's margin recovered step by step, not in one jump.** Operating margin over four quarters went from 2.4% at the end of 2022 to 10.8% at the end of 2024. A test on yearly data called 2024 unusual. The same question asked on quarterly data found nothing unusual.
3. **Losses on Rivian shares explain much of Amazon's 2022 profit drop, but not all of it.** The test flags the drop in net income in three quarters of 2022. Those quarters include Rivian losses of $7.6 billion, $3.9 billion and $2.3 billion before tax. Operating income also fell, from $24.9 billion in 2021 to $12.2 billion in 2022.
4. **A simple seasonal forecast was off by 3.4% on average.** I trained it on data up to 2024 and tested it on the next seven quarters. It expected $708.1 billion for 2025. Amazon reported $716.9 billion.
5. **Late deliveries hurt reviews, but I could not prove that they lose customers.** In a separate Brazilian store dataset, low reviews rose from 13.6% to 43.9% when an order came just after the promised date instead of just before it. The gap in repeat orders was too small to tell from chance (p = 0.29). Only 3.0% of customers ever ordered twice.

![Quarterly analysis page](Screenshots/quarterly_overview.png)

## What is in the project

| Skill | Where |
| --- | --- |
| SQL | Four queries with CTEs and window functions in [`Sql/queries`](Sql/queries) |
| Excel | [`excel/amazon_projection_model.xlsx`](excel/amazon_projection_model.xlsx), a three year projection with live formulas |
| Power BI | Tables, measures and steps in [`Powerbi/BUILD_GUIDE.md`](Powerbi/BUILD_GUIDE.md) |
| Python and pandas | Data checks, metrics, forecasts and cohorts in [`Python`](Python) |
| Statistics | Outlier test, forecast backtest, sample size check, two proportion test, confidence intervals, regression |
| Dashboard | A Streamlit app with three pages |

## The dashboard

### Annual overview

Yearly results with a year filter, two forecast models, an outlier check, a written summary, and the comparison with Zomato, Swiggy and Nykaa. Five yearly points are few, so this page is a summary and not proof.

![Annual overview page](Screenshots/overview.png)

### Quarterly analysis

**Outliers.** Each quarter is compared with the same quarter a year earlier. This removes the holiday season. The score uses the median, so one extreme quarter cannot hide another. A score beyond 3.5 is flagged.

| Metric | Flagged quarters | Why |
| --- | --- | --- |
| Net income | Q1, Q2 and Q4 2022 | Losses on Rivian shares, plus lower operating income in the first two |
| Revenue growth | Q1 and Q2 2021 | Compared with the start of the pandemic |
| Operating margin | None | It moved in steps |
| AWS margin | None | It moved in steps |

![Outlier test on quarterly net income](Screenshots/anomaly_detection.png)

**Forecast.** Four models are scored in two ways. The backtest uses 2020 to 2024 and picks the model. The unseen test covers Q1 2025 to Q3 2026 and is only used to report the error.

| Model | Average miss, backtest | Average miss, unseen quarters |
| --- | --- | --- |
| Last year plus growth (picked) | 1.7% | 3.4% |
| Seasonal line | 1.8% | 4.8% |
| Holt Winters | 3.5% | 3.6% |
| Straight line, no seasons | 7.9% | 5.7% |

Every model was too low by mid 2026, because growth sped up. With so few quarters, the Holt Winters score depends a lot on how the model is set up, so read it with care.

![Forecast against reported revenue](Screenshots/forecast_comparison.png)

**Companies.** In Q4 2024 Amazon grew the slowest and kept the most profit per dollar of sales.

| Company | Growth from a year earlier | Net margin |
| --- | --- | --- |
| Zomato | 64.4% | 1.1% |
| Swiggy | 31.0% | Loss of 20.0% |
| Nykaa | 26.7% | 1.2% |
| Amazon | 10.5% | 10.7% |

### Customer analytics

Amazon does not publish customer data. This page uses the [Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) instead: 98,207 real orders from 94,990 customers in Brazil, from 2016 to 2018. It has customer IDs, delivery dates and reviews, which cohorts and a delivery test need.

**Cohorts.** On average 0.48% of customers ordered again one month after their first order.

![Retention by first order month](Screenshots/cohort_retention.png)

**Does a late delivery drive customers away?** Nobody can deliver parcels late on purpose, so this is a natural comparison and not an A/B test. It compares first orders that arrived up to five days late with orders that arrived on the promised day or up to four days early.

| Outcome | On time | Late | Difference, 95% interval | p value |
| --- | --- | --- | --- | --- |
| Ordered again in 90 days | 0.98% | 0.72% | 0.71 points lower to 0.20 points higher | 0.29 |
| Review of 1 or 2 stars | 13.6% | 43.9% | 28.0 to 32.7 points higher | below 0.001 |

* **Sample size.** To detect a 20% fall in repeat orders, each group needs 35,818 customers. There are 2,088 late ones. The repeat order test is too small to settle the question.
* **Across all orders** the repeat gap does pass the test (p = 0.01). That comparison is weaker, because late orders differ more from the others.
* **Limits.** Delivery was not random. Some late customers were asked for a review before the parcel came, which makes the review gap larger. I looked at the data while designing the test.
* **Conclusion.** Fix late deliveries for the sake of ratings. Test ways to bring customers back separately.

![Delivery test results](Screenshots/delivery_test.png)

## SQL

The queries run on MySQL 8. Load the data first, then run any of them.

**1. Quarter over quarter growth** ([file](Sql/queries/01_quarter_over_quarter_growth.sql))

```sql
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
```

**2. Rolling four quarter sums** ([file](Sql/queries/02_rolling_four_quarters.sql))

```sql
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
```

| Quarter | Revenue, four quarters ($ million) | Operating margin |
| --- | --- | --- |
| Q4 2020 | 386,064 | 5.9% |
| Q4 2022 | 513,983 | 2.4% |
| Q4 2024 | 637,959 | 10.8% |

**3. Segment mix** ([file](Sql/queries/03_segment_mix.sql))

```sql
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
```

| Quarter | AWS | Ads | Retail |
| --- | --- | --- | --- |
| Q4 2020 | 10.1% | 5.9% | 84.0% |
| Q4 2022 | 14.3% | 7.7% | 77.9% |
| Q4 2024 | 15.3% | 9.2% | 75.5% |

**4. Rank the four companies** ([file](Sql/queries/04_company_ranking.sql))

```sql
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
```

The older script [`Sql/amazon_financial_analysis.sql`](Sql/amazon_financial_analysis.sql) has the yearly metrics and outlier check.

## Excel model

[`excel/amazon_projection_model.xlsx`](excel/amazon_projection_model.xlsx) projects revenue and operating margin to 2027 by segment. All results are formulas. Change the scenario in one cell and the whole workbook follows.

| Scenario | Revenue in 2027 | Operating margin in 2027 |
| --- | --- | --- |
| Bear | $815 billion | 9.4% |
| Base | $884 billion | 11.4% |
| Bull | $958 billion | 13.4% |

The sensitivity table shows the 2027 margin for different AWS growth rates and AWS margins. The Check sheet compares the first projected year with what Amazon reported. Revenue was 0.8% too low and operating income 2.5% too low. The Bear and Bull ranges are my own choice, not a company forecast.

## Power BI

[`Powerbi/BUILD_GUIDE.md`](Powerbi/BUILD_GUIDE.md) explains how to build the quarterly and cohort pages, with ready tables, measures and the numbers to check. The [PDF of the older report](Powerbi/Amazon_BI_Work.pdf) is out of date for 2024 and will be replaced.

## Run it

You need Python 3.11 or newer.

```bash
git clone https://github.com/shivaumsharma/Amazon-Financial-Analytics-Project.git
cd Amazon-Financial-Analytics-Project
pip install -r requirements.txt
python -m streamlit run Python/app.py
```

Print all results and save charts to `outputs/charts`:

```bash
python Python/main.py
```

Load the SQL data and run a query:

```bash
mysql -u <user> -p < Sql/quarterly_data.sql
mysql -u <user> -p < Sql/queries/04_company_ranking.sql
```

Run the tests:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

GitHub also runs them on every pull request.

## Project layout

```
data/          company data, Olist summary tables, SOURCES.md
Python/        app.py and views/ (dashboard), analysis modules, build scripts
Sql/           tables, data and queries/
excel/         projection model
Powerbi/       tables/ and BUILD_GUIDE.md
tests/         checks on data, statistics, SQL, Excel, Power BI tables and pages
Screenshots/   images used here
```

## Limits

* Quarterly results are published and reviewed, but only full years are audited.
* Flipkart, Reliance Retail and Tata Digital are left out, because they do not publish separate accounts.
* Swiggy listed in November 2024, so its quarterly results start in April 2023.
* Olist customers are not Amazon customers. The dataset is shared under the `CC BY-NC-SA 4.0` licence.

## Author

Shivaum Shekhar Sharma
B.Tech Computer Science & Engineering (Data Science), Manipal Institute of Technology, Bengaluru

Assisted by Claude.

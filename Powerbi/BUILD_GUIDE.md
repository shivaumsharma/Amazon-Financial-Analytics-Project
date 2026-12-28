# Build the quarterly and cohort pages in Power BI

A `.pbix` file can only be made in Power BI Desktop, so this folder holds the tables and the steps.
Plan for three pages: Quarterly view, Forecast and anomalies, Customer cohorts.

The measures below have not been run in Power BI yet. Step 6 gives the numbers each one must show.

> `Amazon_BI_Work.pdf` is the old report. It still shows the 2024 placeholder values
> (total revenue 2,564.64 and net income 118.40). The filings give 2,582.60 and 141.65.
> Replace the PDF once the new report is ready.

## 1. Load the tables

1. Run `python Python/export_powerbi_tables.py` if the data has changed.
2. In Power BI Desktop choose **Get data**, then **Text/CSV**. Load each file in `Powerbi/tables`.
3. For `cohort_retention` choose **Transform data** and set `Cohort` to **Text**. Power BI reads `2017-01` as a date otherwise.
4. Check that `Quarter` is **Text** in every table.

| Table | One row per |
| --- | --- |
| dim_quarter | calendar quarter, Q1 2020 to Q3 2026 |
| amazon_quarterly | quarter, USD millions |
| company_quarterly | company and quarter, USD millions |
| segment_mix | segment and quarter (from Q3 2020) |
| anomalies | metric and quarter |
| forecast_check | quarter after 2024 |
| cohort_retention | first order month and months since then |
| repeat_summary | count of customers or orders |
| delivery_test | group and outcome |
| reviews_by_day | days after the promised date |

## 2. Connect the tables

In **Model view** drag `dim_quarter[Quarter]` to `Quarter` in `amazon_quarterly`, `company_quarterly`,
`segment_mix`, `anomalies` and `forecast_check`. Each link is one to many (or one to one) with a single filter
direction, from `dim_quarter`. The four customer tables stay on their own.

Select `dim_quarter[Quarter]`, choose **Sort by column**, then `Quarter_Index`. Use this column on every quarter axis.

## 3. Add the measures

Create each one with **New measure**.

```dax
Revenue = SUM ( amazon_quarterly[Total_Revenue] )

Operating Income = SUM ( amazon_quarterly[Operating_Income] )

Operating Margin = DIVIDE ( [Operating Income], [Revenue] )

AWS Margin =
DIVIDE ( SUM ( amazon_quarterly[AWS_Operating_Income] ), SUM ( amazon_quarterly[AWS_Revenue] ) )

Revenue QoQ =
VAR ThisIndex = MAX ( dim_quarter[Quarter_Index] )
VAR Previous =
    CALCULATE ( [Revenue], FILTER ( ALL ( dim_quarter ), dim_quarter[Quarter_Index] = ThisIndex - 1 ) )
RETURN
    IF ( NOT ISBLANK ( [Revenue] ) && NOT ISBLANK ( Previous ), DIVIDE ( [Revenue] - Previous, Previous ) )

Revenue YoY =
VAR ThisIndex = MAX ( dim_quarter[Quarter_Index] )
VAR Previous =
    CALCULATE ( [Revenue], FILTER ( ALL ( dim_quarter ), dim_quarter[Quarter_Index] = ThisIndex - 4 ) )
RETURN
    IF ( NOT ISBLANK ( [Revenue] ) && NOT ISBLANK ( Previous ), DIVIDE ( [Revenue] - Previous, Previous ) )

Revenue TTM =
VAR ThisIndex = MAX ( dim_quarter[Quarter_Index] )
VAR LastFour =
    FILTER (
        ALL ( dim_quarter ),
        dim_quarter[Quarter_Index] > ThisIndex - 4 && dim_quarter[Quarter_Index] <= ThisIndex
    )
VAR QuartersFound = CALCULATE ( COUNTROWS ( amazon_quarterly ), LastFour )
RETURN
    IF ( QuartersFound = 4, CALCULATE ( [Revenue], LastFour ) )

Operating Margin TTM =
VAR ThisIndex = MAX ( dim_quarter[Quarter_Index] )
VAR LastFour =
    FILTER (
        ALL ( dim_quarter ),
        dim_quarter[Quarter_Index] > ThisIndex - 4 && dim_quarter[Quarter_Index] <= ThisIndex
    )
RETURN
    DIVIDE ( IF ( NOT ISBLANK ( [Revenue TTM] ), CALCULATE ( [Operating Income], LastFour ) ), [Revenue TTM] )

Company Net Margin =
DIVIDE ( SUM ( company_quarterly[Net_Income_USD_Mn] ), SUM ( company_quarterly[Revenue_USD_Mn] ) )

Growth Rank =
VAR ThisGrowth = CALCULATE ( AVERAGE ( company_quarterly[Growth_YoY_Pct] ) )
RETURN
    IF (
        NOT ISBLANK ( ThisGrowth ),
        RANKX (
            ALL ( company_quarterly[Company] ),
            CALCULATE ( AVERAGE ( company_quarterly[Growth_YoY_Pct] ) )
        )
    )

Forecast Miss =
AVERAGEX (
    forecast_check,
    ABS ( DIVIDE ( forecast_check[Forecast_USD_Mn], forecast_check[Reported_USD_Mn] ) - 1 )
)

Retention =
DIVIDE ( SUM ( cohort_retention[Active_Customers] ), SUM ( cohort_retention[Cohort_Size] ) )

Repeat Purchase Rate =
DIVIDE (
    CALCULATE ( SUM ( repeat_summary[Value] ), repeat_summary[Metric] = "Repeat_Customers" ),
    CALCULATE ( SUM ( repeat_summary[Value] ), repeat_summary[Metric] = "Customers" )
)
```

Format the margin, growth, retention and rate measures as percentages. Use two decimals for `Retention`.

## 4. Build the pages

**Page 1. Quarterly view**

1. Slicer: `dim_quarter[Year]`, with 2025 and 2026 cleared.
2. Four cards: `Revenue`, `Revenue YoY`, `Operating Margin`, `AWS Margin`. They follow the last quarter picked, so
   add a `Quarter` slicer set to one value next to them.
3. Column chart: `Quarter` by `Revenue`.
4. Line chart: `Quarter` by `Operating Margin TTM`. Keep it apart from the revenue chart. Do not use two axes.
5. 100% stacked column chart: `Quarter` by `segment_mix[Revenue_USD_Mn]`, legend `Segment`.
6. Table: `Company`, `Growth_YoY_Pct` (average), `Growth Rank`, `Company Net Margin`, filtered to `2024Q4`.

**Page 2. Forecast and anomalies**

1. Line chart: `forecast_check[Quarter]` with `Reported_USD_Mn` and `Forecast_USD_Mn`.
2. Card: `Forecast Miss`.
3. Column chart: `anomalies[Quarter]` by `Value`, with a single choice slicer on `Metric`. Under **Format**, **Columns**,
   **Color**, press **fx** and use a rule on `Is_Anomaly` to turn flagged quarters red.
4. Table: `Quarter`, `Metric`, `Robust_Z`, `Note`, filtered to `Is_Anomaly` is True.

**Page 3. Customer cohorts**

1. Card: `Repeat Purchase Rate`.
2. Matrix: rows `Cohort`, columns `Month_Number`, values `Retention`. Filter `Month_Number` to 1 to 12. Turn row totals
   off. Under **Cell elements** turn on **Background color**, white to dark blue.
3. Column chart: `reviews_by_day[Days_Late]` by `Low_Review_Pct`.
4. Table: every column of `delivery_test`.
5. Text box: "Olist, Brazil, 2016 to 2018. These are not Amazon customers. Data: Olist on Kaggle, CC BY-NC-SA 4.0."

## 5. Save

Save as `Amazon_BI_Work.pbix` (Git ignores it) and export the PDF over the old one.

## 6. Check these numbers

| Where | Filter | Must show |
| --- | --- | --- |
| Revenue | 2024 | 637,959 |
| Revenue QoQ | 2024Q4 | 18.2% |
| Revenue YoY | 2024Q4 | 10.5% |
| Revenue TTM | 2020Q4 | 386,064 |
| Revenue TTM | 2020Q3 | blank |
| Operating Margin TTM | 2022Q4 | 2.4% |
| Operating Margin TTM | 2024Q4 | 10.8% |
| AWS Margin | 2024Q4 | 36.9% |
| AWS share in the segment chart | 2024Q4 | 15.3% |
| Growth Rank | 2024Q4 | Zomato 1, Swiggy 2, Nykaa 3, Amazon 4 |
| Company Net Margin | Swiggy, 2024Q4 | (20.0%) loss |
| Forecast Miss | none | 3.4% |
| Flagged anomalies | none | 5 rows |
| Repeat Purchase Rate | none | 3.0% |
| Retention, column total | month 1 | 0.48% |
| delivery_test, low review, near the promise | none | 13.6 and 43.9 |

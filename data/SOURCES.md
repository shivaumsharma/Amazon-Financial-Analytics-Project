# Data Sources

## Amazon (`Amazon_raw_data.xlsx`)
Figures are Amazon.com Inc.'s consolidated, audited results in USD billions, taken from Amazon's
quarterly/full-year earnings releases and 10-K filings (SEC EDGAR / ir.aboutamazon.com):

- Total Revenue, Operating Income, Net Income, segment sales (North America, International, AWS) —
  Amazon Q4 earnings releases, FY2020–FY2024.
- Advertising Revenue — Amazon "Advertising services" revenue line, disclosed in quarterly/annual filings.
- CFO (Cash Flow from Operating Activities) and Capex (purchases of property & equipment) — Amazon
  consolidated statements of cash flows, FY2020–FY2024.

All figures are full fiscal (calendar) year results, in $ billions, rounded to 2 decimals.

Two values were corrected in December 2026, after checking them against the filings:

| Cell | Before | Now | Source |
| --- | --- | --- | --- |
| 2020 Advertising Revenue | 21.45 | 19.77 | Amazon 2021 annual report, advertising services 19,773. The old value was the former "Other" line. |
| 2023 Capex | 52.86 | 52.73 | Amazon 10-K for 2023, purchases of property and equipment 52,729. |

## Indian market comparison (`indian_market_comparison.csv`)
Zomato (Eternal Ltd), Swiggy Ltd, and FSN E-Commerce Ventures Ltd (Nykaa) are publicly listed on the
NSE/BSE and file audited consolidated results. Revenue and net income figures (INR crore) are sourced
from consolidated financial statements as aggregated by stockanalysis.com, cross-checked against press
coverage of official results (e.g., Zomato FY24 net profit of ₹351 Cr, Swiggy FY24 net loss of ₹2,350 Cr).

Flipkart, Reliance Retail, and Tata Digital are **not included** — they don't file standalone public
financial statements (Flipkart is a private Singapore-domiciled entity with only partial regulatory
filings; Reliance Retail and Tata Digital report only as consolidated segments inside larger parent
company results), so comparable figures aren't independently verifiable. They remain a documented
future-work item rather than fabricated data points.

### Fiscal year alignment
Indian companies report on an **April–March** fiscal year; Amazon reports on a **calendar year**. Each
Indian FY is aligned to the Amazon calendar year with the greatest overlap (9 of 12 months), e.g. Indian
FY2024 (Apr 2023–Mar 2024) is aligned to Amazon CY2023. This is a standard approximation for cross-market
comparison, not a precise quarter-for-quarter match — see `Amazon_Aligned_Year` column.

### Currency conversion
Revenue/net income are converted to USD at approximate average annual RBI reference rates for each
fiscal year (₹74.5, ₹80.4, ₹82.8, ₹84.5 per USD for FY22–FY25 respectively). This is for illustrative,
order-of-magnitude comparison only — not a precise treasury-grade FX conversion.

Pulled: August 2026 (annual files).

---

# Quarterly data

**Audited or not.** Only full year results are audited. Quarterly results are published by the companies
and reviewed by their auditors in a limited way, but they are not audited. The full year totals below are.

## Amazon (`amazon_quarterly.csv`, Q1 2020 to Q4 2024, USD millions)

| ID | Document | Used for |
| --- | --- | --- |
| A1 | [Q4 2020 earnings release](https://s2.q4cdn.com/299287126/files/doc_financials/2020/q4/Amazon-Q4-2020-Earnings-Release.pdf) | 2020 quarters |
| A2 | [Q4 2021 earnings release](https://s2.q4cdn.com/299287126/files/doc_financials/2021/q4/business_and_financial_update.pdf) | 2021 quarters. Advertising and Other for Q3 and Q4 2020 |
| A4 | [Q4 2022 earnings release](https://s2.q4cdn.com/299287126/files/doc_financials/2022/q4/Q4-2022-Amazon-Earnings-Release.pdf) | 2022 quarters |
| A5 | [Q4 2023 earnings release](https://s2.q4cdn.com/299287126/files/doc_financials/2023/q4/AMZN-Q4-2023-Earnings-Release.pdf) | 2023 quarters |
| A6 | [Q4 2024 earnings release](https://s2.q4cdn.com/299287126/files/doc_financials/2024/q4/AMZN-Q4-2024-Earnings-Release.pdf) | 2024 quarters |
| SEC | [SEC company facts for Amazon](https://data.sec.gov/api/xbrl/companyfacts/CIK0001018724.json) | CFO and capex. Check of revenue, operating income and net income |

* CFO and capex are filed as year to date totals. Each quarter is the difference between two totals.
* Capex is purchases of property and equipment, before sale proceeds.
* Advertising and Other are blank for Q1 and Q2 2020. Amazon did not report advertising on its own for
  those two quarters, so no number is filled in.
* Checks: every quarter matches the SEC data. The three segments add up to total revenue and operating
  income in every quarter. The four quarters add up to the annual sheet.

Rivian gains and losses quoted in the app come from these releases:
[Q4 2021](https://s2.q4cdn.com/299287126/files/doc_financials/2021/q4/business_and_financial_update.pdf) (gain of $11.8 billion),
[Q1 2022](https://s2.q4cdn.com/299287126/files/doc_financials/2022/q1/Q1-2022-Amazon-Earnings-Release.pdf) (loss of $7.6 billion),
[Q2 2022](https://s2.q4cdn.com/299287126/files/doc_financials/2022/q2/Q2-2022-Amazon-Earnings-Release.pdf) (loss of $3.9 billion),
[Q4 2022](https://s2.q4cdn.com/299287126/files/doc_financials/2022/q4/Q4-2022-Amazon-Earnings-Release.pdf) (loss of $2.3 billion).

The 2020 advertising total comes from the [2021 annual report](https://s2.q4cdn.com/299287126/files/doc_financials/2022/ar/Amazon-2021-Annual-Report.pdf).

## Amazon after 2024 (`amazon_quarterly_holdout.csv`, Q1 2025 to Q3 2026)

These quarters are used only to score the forecasts and are never used to train or pick a model. They come
from the SEC company facts file above. The filing number is in the `SEC_Accession` column. The 2025 segment
results in the Excel model come from the
[Q4 2025 earnings release](https://ir.aboutamazon.com/news-release/news-release-details/2026/Amazon-com-Announces-Fourth-Quarter-Results/default.aspx).

## Zomato, Swiggy and Nykaa (`indian_quarterly.csv`, INR millions, consolidated)

| ID | Document | Used for |
| --- | --- | --- |
| Z1 | [Zomato Q2 FY22 letter and results](https://nsearchives.nseindia.com/corporate/ZomatoLimitedQ2FY22ShareholdersLetterandResults_10112021195601.pdf) | Q1 and Q2 FY22 |
| Z2 | [Zomato Q3 FY23 letter and results](https://b.zmtcdn.com/investor-relations/0cbad1232212dcba9415e24446fd01fd_1730904472.pdf) | Q3 FY22 to Q3 FY23 |
| Z3 | [Zomato Q4 FY24 letter and results](https://nsearchives.nseindia.com/corporate/ZOMATO_13052024151206_Shareholderlettersigned.pdf) | Q4 FY23, Q4 FY24 |
| Z4 | [Zomato Q2 FY25 results](https://nsearchives.nseindia.com/corporate/ZomatoOutcomeSigned_22102024153008.pdf) | Q1 and Q2 FY24, Q1 and Q2 FY25 |
| Z5 | [Zomato Q3 FY25 results](https://nsearchives.nseindia.com/corporate/ZOMATO_20012025201000_Zomatointegratedfilingsigned.pdf) | Q3 FY24, Q3 FY25 |
| Z6 | [Zomato Q4 FY25 letter (mirror copy)](https://files.tijorifinance.com/insight/india/43813/Earnings%20Release/ER-May25.pdf) | Q4 FY25 |
| S1 | [Swiggy Q2 FY25 results](https://www.bseindia.com/xml-data/corpfiling/AttachHis/4b6790fb-6b62-44d5-a20d-da9e1ffa9128.pdf) | Q1 and Q2 FY24, Q1 and Q2 FY25 |
| S2 | [Swiggy Q3 FY25 letter and results](https://nsearchives.nseindia.com/corporate/SWIGGY_05022025165026_Lettertoshareholder_Q3.pdf) | Q3 FY24, Q3 FY25 |
| S3 | [Swiggy Q4 FY25 letter and results](https://nsearchives.nseindia.com/corporate/SWIGGY_09052025161721_Covering_Letter_Letter_to_Shareholders.pdf) | Q4 FY24, Q4 FY25 |
| N1 | [Nykaa Q1 FY23 presentation](https://www.bseindia.com/xml-data/corpfiling/AttachHis/a159374c-de98-4015-95cc-77c7bffb108f.pdf) | Q1 FY22 |
| N2 | [Nykaa Q3 FY22 press release](https://nsearchives.nseindia.com/corporate/NYKAA_09022022180125_PressReleaseUnauditedFS.pdf) | Q2 and Q3 FY22, with the [results filing](https://www.bseindia.com/xml-data/corpfiling/AttachHis/b0c6d542-db4b-4221-8274-8145e49adcd7.pdf) |
| N3 | [Nykaa Q4 FY22 press release](https://nsearchives.nseindia.com/corporate/NYKAA_27052022171626_PressReleaseFSMar22.pdf) | Q4 FY22 |
| N4 | [Nykaa Q1 FY24 results](https://nsearchives.nseindia.com/corporate/OutcomeofBMFinancialResultsQ1FY24_11082023154721.pdf) | Q1 FY23, Q4 FY23, Q1 FY24, FY23 total |
| N5 | [Nykaa Q2 FY24 presentation](https://www.bseindia.com/xml-data/corpfiling/AttachHis/d171861b-7cb8-45d6-a68b-1603ea10549d.pdf) | Q2 FY23, Q2 FY24 |
| N6 | [Nykaa Q4 FY24 presentation](https://www.bseindia.com/xml-data/corpfiling/AttachHis/d57ee441-5999-454d-8cc7-19e43961e7e9.pdf) | Q3 and Q4 FY24 |
| N7 | [Nykaa Q1 FY26 results](https://www.bseindia.com/xml-data/corpfiling/AttachHis/e881a163-2b8f-403e-a675-bb68eddde6a4.pdf) | Q1 and Q4 FY25 |
| N8 | [Nykaa Q2 FY26 results](https://www.bseindia.com/xml-data/corpfiling/AttachHis/50ad1c87-6881-4cc0-a877-23fc323f1181.pdf) | Q2 FY25 |
| N9 | [Nykaa Q3 FY26 results](https://nsearchives.nseindia.com/corporate/NYKAA_05022026154252_Final.pdf) | Q3 FY25 |

* **Derived quarters.** The `Method` column says when a quarter is not printed directly and was worked out
  from printed totals, for example "half year less Q2".
* **Calendar quarters.** Q1 of an Indian fiscal year is April to June, which is calendar Q2. The
  `Calendar_Quarter` column lines the companies up exactly, so the quarterly view needs no approximation.
* **Swiggy** listed in November 2024. Its filings give quarters from Q1 FY24, so earlier ones are left out.
* **Zomato** bought Blinkit in August 2022, which lifts its growth until the middle of 2023.
* **Exchange rates** are the same yearly averages as in the annual file. Growth is measured in rupees.
* **Profit definition.** Quarterly profit is profit for the period, before the share of minority owners.
  The annual file uses the owners' share. This moves Nykaa in every year (FY25: 72.07 against 66.08 crore)
  and Zomato in FY22 (a loss of 1,222.5 against 1,208.7 crore). The other years match.

---

# Customer data (`olist/`)

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce),
Kaggle, version 2, licence [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
Real, anonymised orders from a Brazilian online marketplace, 2016 to 2018.

The raw files are not in this repository. `Python/build_customer_tables.py` turns them into the small summary
tables in `data/olist/`. Those tables, and the copies in `Powerbi/tables/`, are shared under the same licence.

* Canceled and unavailable orders are left out. A customer is a `customer_unique_id`.
* Cohorts run from January 2017 to August 2018. Months outside that range hold very few orders.
* The delivery test uses first orders delivered by 30 May 2018, so every customer can be followed for 90 days.
* A low review is 1 or 2 stars. When an order has several reviews, the first answer is used.

Pulled: December 2026.

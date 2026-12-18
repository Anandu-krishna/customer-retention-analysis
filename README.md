# GrowthPulse | When do buyers come back?

[Explore the live dashboard](https://anandu-growthpulse.matteounce512.chatgpt.site) · [Read the experiment plan](PILOT.md) · [View the SQL](cohorts.sql)

By Anandu Krishna Panicker · Python, SQLite and interactive HTML

A 30-day report would miss **219 of the 383 buyers** who returned within 90 days. I compared eight monthly groups of buyers from a UK retailer to see how the reporting window changes that picture. I’d track day 30 as an early signal and use day 90 to judge longer-term repeat purchases.

## What happened

|Time since first observed purchase|Buyers who returned|Cumulative share of 907|
|---|---:|---:|
|7 days|31|3.4%|
|14 days|74|8.2%|
|30 days|164|18.1%|
|60 days|292|32.2%|
|90 days|383|42.2%|

219 of 383 repeat buyers, or 57.2%, first returned on days 31–90. Of the 743 without a repeat by day 30, 29.5% returned over the next 60 days. These two percentages use different denominators. No marketing treatment is recorded, so neither percentage measures lift.

## Canadian business context

[Smile.io's IMGadgets case study](https://smile.io/customers/imgadgets) reports a 32% year-over-year rise in purchase frequency among members of a Canadian brand's program. That is a different metric from the share of buyers making a second purchase in 90 days. The case motivates a question for a Canadian loyalty startup. None of its customer data is used here.

## Reproduce on Windows

Use Python 3.12. Open a terminal in the extracted folder. The first run downloads the public workbook, checks its SHA-256 hash and builds local.db. Alternatively, put the original online_retail_II.xlsx from UCI in the folder.

~~~powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe prepare.py
.venv\Scripts\python.exe build.py
~~~

- prepare.py uses the second worksheet starting December 1, 2010 to resolve overlapping periods. It removes missing buyer IDs, cancellations and nonpositive quantities or prices. Multiple orders on one date are one shopping day. The output/audit.json file records each exclusion.
- cohorts.sql ranks visits and finds the next date with LEAD. The cohort filter runs after ranking. Applying it earlier would treat existing customers as first-time buyers.
- build.py independently checks every cumulative total with pandas, verifies the buyer count and checks monotonicity before generating the HTML and CSV.
- output/cohorts.csv has one row per month and market. Buyers are assigned once. Columns d7 through d90 count distinct buyers who returned within each window. These columns overlap, so never sum them across windows.
- template.html is the source for the interactive charts. The published dashboard contains aggregate counts only. Keep raw workbooks and databases out of the public repository.

## Cross-check the result

In [the cohort table](output/cohorts.csv), divide the sum of d30 by the sum of buyers and repeat for d90. This gives 18.1% and 42.2%. Averaging the monthly percentages directly would give small groups as much weight as large ones.

## Data rights and limitations

Daqing Chen (2012), [Online Retail II](https://doi.org/10.24432/C5CG6D), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Source and download](https://archive.ics.uci.edu/dataset/502/online+retail+ii). Derived counts are cleaned, filtered and aggregated. The original data covers a UK gift retailer serving many wholesalers, December 2009 to December 2011. Purchase days reflect positive transactions and may include later-refunded orders. No margin, exposure or subscriber data is inferred. Returning customers from before the observation period can appear new. January–August 2011 provides at least 13 months of lookback and a full 90 days for every buyer. The country grouping uses the first day and combines any ambiguous countries with other markets. These rates are historical and specific to this sample.

## Additional work

- segments.sql produces the one-year RFM snapshot. Gross line spend is quantity times price before refund reconciliation. Repeated positive line items are retained because the source has no unique line key. The RFM table is separate from the entry cohorts.
- build.py checks the daily curves, computes the segmentation and trains a logistic regression on the January–March subset without a repeat by day 30. The April–June gap prevents outcome leakage. July and August are the untouched chronological test set. The weak AUC of 0.537 argues against using these scores for outreach.
- pilot.html contains a proposed experiment and sample size calculator. No campaign has been run.
- The page uses a fixed dataset. If changing the date range or replacing the input, update the narrative and fixed cohort checks before publishing.
- For static hosting, serve index.html, pilot.html and GrowthPulse-source.zip together. The source archive holds only analytics files and aggregates. Run python package.py after building to refresh it.

Independent portfolio project with AI assistance for code and analysis. No client affiliation.

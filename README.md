# Zippto Night Owl

**End the blanket ₹25 delivery waiver.** From 28 September to 22 November 2026, Zippto lost ₹6.32 lakh on 29,343 night deliveries. Free delivery increased orders per assigned user by 14.85% but reduced night contribution before store costs by ₹12.48 per assigned user.

[Live Streamlit dashboard](https://zippto-night-owl-prince-26.leanpassionflower65.chatgpt.site/streamlit) · [Instant view](https://zippto-night-owl-prince-26.leanpassionflower65.chatgpt.site/) · [Full report](https://zippto-night-owl-prince-26.leanpassionflower65.chatgpt.site/report.pdf) · [One-page CFO memo](reports/CFO-memo.pdf) · [All 12 answers and exact queries](results/answers.csv) · [SQL](sql/answers.sql)

| Eight weeks since launch | Night | Day |
|---|---:|---:|
| Delivered orders | 29,343 | 144,383 |
| Gross basket | ₹475.08 | ₹575.30 |
| On time | 80.31% | 66.58% |
| Refunded share of GMV | 2.72% | 1.81% |
| Contribution per order | −₹21.52 | ₹97.17 |

## Run the dashboard

The public app uses [Stlite](https://github.com/whitphx/stlite) to run Streamlit in the browser. The instant view stays interactive while Python loads. If you have already changed filters, you can keep your selection or switch to Streamlit with the default filters.

The app uses aggregate data checked into this repository. No customer records, database credentials or external model keys are needed. Use Python 3.12 from the repository root.

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# For macOS or Linux use source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Choose a city, time band, week and assignment group. Select a city name to inspect its stores, then a store to see its trend and cost breakdown. Repeat means the share of buyers with two or more deliveries **within the selected slice**. The experiment and forecast tabs use the full network. Ask the data supports specific metric lookups and Q1–Q12. It uses fixed rules, so check the scope printed in each response.

The Streamlit entry point renders the same HTML and JavaScript component as the instant view. Running `python export.py output` creates an offline dashboard at `output/index.html` and a browser Streamlit entry at `output/streamlit.html`. The browser runtime downloads Python on first load.

## Reproduce the work

Download the [competition dataset v1.1](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) and extract the seven source files into `data/raw/`. The raw directory is ignored. You can supply another extracted directory as the positional argument.

```sh
python -m pip install -r requirements-analysis.txt
python build.py data/raw
python verify.py data/raw
python report.py
python tests/check_outputs.py
```

The first command installs all analysis and rendering dependencies. The build reads orders, customers, stores, riders, experiment assignment, hourly rider costs and the cost sheet. Without an argument, both analysis scripts look one directory above this repository. Report text is specific to v1.1. Re-render on Windows with Segoe UI and Consolas or Linux with DejaVu Sans and DejaVu Sans Mono.

| File | Purpose |
|---|---|
| [sql/clean.sql](sql/clean.sql) | Normalize events, link refunds, build the store calendar, price each delivery and include non-buyers |
| [build.py](build.py) | Load files, validate joins, execute answer SQL and materialize 2,349 dashboard selections |
| [verify.py](verify.py) | Independent reconciliation using Python's standard library and the original CSV files |
| [results/quality.json](results/quality.json) | Counts, spelling and time-zone changes, test exclusions and calendar coverage |
| [results/economics.csv](results/economics.csv) | GMV to contribution by city and band, with [hourly detail](results/hourly.csv) and [store calendar](results/calendar.csv) |
| [experiment.py](experiment.py) | Randomization checks, customer-level uncertainty, weekly decay, day halo and forecast backtesting |
| [results/experiment.csv](results/experiment.csv) | Absolute effects, 95% intervals, p-values and relative changes where meaningful |
| [results/weekly.csv](results/weekly.csv) | Night frequency and relative lift by week |
| [results/halo.csv](results/halo.csv) and [forecast.csv](results/forecast.csv) | Day demand by cohort and four-week scenarios |

## Interpretation

- Night covers 00:00 up to 04:00 IST. Launch is 28 September 2026 at local midnight. The first eight weeks serve as a baseline.
- Normalize every UTC timestamp and use store city before checking duplicates. Refund event IDs end in `-R`. Attribute refunded GMV to the original delivered order.
- Revenue follows the supplied sheet, 22% × (GMV − discount) + delivery fee. Subtract the local hourly rider cost, ₹7 packaging and the night store allocation. Refunds reduce net GMV. Page 3 shows a refund-sensitive alternative.
- Each of 16 stores incurs ₹2,300 on each of 56 dates. Every scheduled night had orders. The calendar includes zero-volume nights and would pool those bills within city and week, with reconciliation checks that fail if any spend is lost.
- The assignment is the unit of inference. Conversion, frequency and user-level margin include non-buyers. Ratio confidence intervals use customer-level influence values. Shared capacity, multiple testing and a short time series limit interpretation.
- Eight weeks support a simple baseline of 3,538 night orders per week if the offer stays unchanged. Update the forecast after any pricing change.

AI assisted with profiling, implementation, analysis and drafting. The report documents the refund-key correction and independent verification. Review the code and assumptions before relying on a result.

# FinOpsFlow – Member 4: Dashboard & Integration

Responsibilities (from the team work division):

- Design the project dashboard
- Display spending, unit economics, forecasts and anomalies
- Connect the modules and check that the complete system works

## Files added by Member 4

```
FineopsFlow/
├── src/dashboard_app.py              # interactive Streamlit + Plotly dashboard (6 pages)
├── src/dashboard_data.py             # shared data layer: DuckDB first, CSV fallback, KPIs, recommendations
├── src/build_static_dashboard.py     # single-file HTML dashboard (no Python needed to view it)
├── src/make_dashboard_snapshot.py    # one-page PNG of the dashboard for the report / PPT
├── src/integration_check.py          # 53 end-to-end checks across all four modules
├── src/run_pipeline.py               # one command: Member 1 → 2 → 3 → tests → dashboards
├── .streamlit/config.toml            # dashboard theme
├── requirements.txt                  # every package the whole project needs
├── reports/finopsflow_dashboard.html # static dashboard (open in any browser)
├── reports/figures/05_dashboard_overview.png
├── reports/integration_test_report.md / integration_test_results.csv
└── README_member4.md
```

## How to run

1. Copy these files into the shared `FineopsFlow` folder (same layout as Members 1 and 3).
2. `pip install -r requirements.txt`
3. Run everything end to end:
   ```
   python src/run_pipeline.py            # Member 1 → 2 → 3, integration tests, static dashboard, PNG
   streamlit run src/dashboard_app.py    # live dashboard at http://localhost:8501
   ```
   Or do both at once with `python src/run_pipeline.py --serve`.

To view without installing anything, open `reports/finopsflow_dashboard.html` in a browser. It needs internet access to load Chart.js.

## System architecture

```
Member 1  generate_data.py ──► data/raw/ (billing CUR, business metrics, anomaly ground truth)
                                   │
Member 2  cleaning + FOCUS ──► data/finopsflow.duckdb  (table focus_billing)
                                   │
Member 3  analytics_ml.py ───► m3_* tables (DuckDB + data/processed/*.csv)
                                   │
Member 4  dashboard_data.py ─► dashboard_app.py (Streamlit) · build_static_dashboard.py (HTML)
          integration_check.py checks every hand-over
          run_pipeline.py runs the chain in order
```

`dashboard_data.py` reads the `m3_*` tables from DuckDB when it's available, and otherwise from the CSVs. Both dashboards use this module, so they always show the same numbers.

## Dashboard pages

| Page | What it shows | Source tables |
|---|---|---|
| Overview | 5 KPI tiles (total spend, latest month, cost per 1k tx, next-quarter forecast, anomalies), actual + forecast trend, recommended actions | `m3_monthly_spend`, `m3_forecast_monthly`, `m3_waste_signals`, `m3_pricing_mix` |
| Spending | by service, team, environment; pricing mix H1 vs H2; waste signals | `m3_spend_by_*`, `m3_pricing_mix`, `m3_waste_signals` |
| Unit economics | cost per 1,000 transactions and per active user by team, loaded cost, volume, Jan vs Dec table, daily drill-down | `m3_unit_economics_monthly/daily` |
| Forecast | 90-day forecast with 95% band, per-team forecast, hold-out test of all models | `m3_forecast_*` |
| Anomalies | incident feed with severity and root cause, timeline, excess cost | `m3_anomalies_detected` |
| Model & data | model evaluation tables, data source of every table, latest integration report | `m3_*_evaluation`, `integration_test_report.md` |

Sidebar filters (month range and team) apply across pages.

**Recommended actions** are generated from the data, not hard-coded: rightsizing idle non-prod resources ($105k), weekend dev shutdown ($29k), commitment coverage (on-demand is still 64%), tagging enforcement (2.2% untagged), and budget alerts for repeat incident types.

## Headline numbers on the dashboard

| KPI | Value |
|---|---|
| Total 2025 spend | $871,557 (+34% Jan → Dec) |
| Dec 2025 spend | $83,884 (−1.1% MoM) |
| Blended cost per 1,000 transactions | $0.385 (−8.6% since Jan) |
| Q1 2026 forecast | $253,077 (range $239k – $267k) |
| Anomalies | 8 incident-days, $1,531 excess spend, F1 0.94 |

## Integration testing

`python src/integration_check.py` writes `reports/integration_test_report.md`. It exits with code 1 if any check fails.

| Group | What is checked |
|---|---|
| M1 | Raw files exist and have the expected columns |
| M2 | Member 2's FOCUS dataset is present in DuckDB or as CSV |
| M3 | All 15 `m3_*` tables exist, are non-empty, and have the columns the dashboard reads |
| R | Totals agree by month, service, team and environment. Shares add to 100%. Processed total is within 1% of the deduplicated raw billing |
| UE | Transactions match Member 1's business metrics. Cost per 1k is recomputed. Loaded cost ≥ direct cost |
| FC | 3 months forecast, bands are ordered, daily and per-team forecasts sum to the monthly totals, best model beats the naive baseline |
| AN | Severity matches the ratio. Excess cost = cost − baseline. TP/FP/FN are recomputed from the ground truth. Every incident is caught on at least one day |
| D | Streamlit app compiles, HTML dashboard builds, required packages are installed |

**Latest run: 48 passed, 5 warnings, 0 failed.** The warnings:

1. **Member 2's DuckDB file isn't in the shared files yet**, so Member 3 ran on its raw-data fallback. Once `data/finopsflow.duckdb` (table `focus_billing`) is added, re-run `python src/run_pipeline.py`. If Member 2's script has a different name from the ones listed in `MEMBER2_SCRIPTS` at the top of `run_pipeline.py`, add it there.
2. One missed incident-day (20 Aug, analytics EC2). This is the known tagging limit documented by Member 3, and the incident was still caught on 19 Aug.
3. `streamlit`, `plotly` and `duckdb` weren't installed on the test machine. `pip install -r requirements.txt` clears these.

## Limitations

- The HTML dashboard loads Chart.js from a CDN, so it needs internet access to show charts. The Streamlit app doesn't.
- The dashboard reads pre-computed tables. To see new data, re-run the pipeline, then use **Reload data** in the sidebar.
- The data is synthetic (see Member 1). Real CUR exports would need Member 2's FOCUS mapping to be in place first.

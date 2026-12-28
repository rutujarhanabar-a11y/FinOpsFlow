# FinOpsFlow – Integration Test Report

Run: 2026-12-09 23:45  
Result: **48 passed, 5 warnings, 0 failed**

| ID | Check | Status | Detail |
|---|---|---|---|
| M1 | cloud_billing_raw.csv present | PASS | data/raw/cloud_billing_raw.csv |
| M1 | cloud_billing_raw.csv columns | PASS | 10 columns |
| M1 | business_metrics.csv present | PASS | data/raw/business_metrics.csv |
| M1 | business_metrics.csv columns | PASS | 4 columns |
| M1 | anomaly_ground_truth.csv present | PASS | data/raw/anomaly_ground_truth.csv |
| M1 | anomaly_ground_truth.csv columns | PASS | 5 columns |
| M2 | Member 2 FOCUS dataset available | WARN | not found - Member 3 used its raw-data fallback; add Member 2's data/finopsflow.duckdb (table focus_billing) and re-run |
| M3 | m3_monthly_spend schema | PASS | 12 rows from csv |
| M3 | m3_spend_by_service schema | PASS | 12 rows from csv |
| M3 | m3_spend_by_team schema | PASS | 12 rows from csv |
| M3 | m3_spend_by_env schema | PASS | 3 rows from csv |
| M3 | m3_pricing_mix schema | PASS | 4 rows from csv |
| M3 | m3_waste_signals schema | PASS | 7 rows from csv |
| M3 | m3_unit_economics_monthly schema | PASS | 36 rows from csv |
| M3 | m3_unit_economics_daily schema | PASS | 1,095 rows from csv |
| M3 | m3_forecast_daily schema | PASS | 90 rows from csv |
| M3 | m3_forecast_monthly schema | PASS | 3 rows from csv |
| M3 | m3_forecast_by_team schema | PASS | 15 rows from csv |
| M3 | m3_forecast_holdout schema | PASS | 92 rows from csv |
| M3 | m3_forecast_evaluation schema | PASS | 3 rows from csv |
| M3 | m3_anomalies_detected schema | PASS | 16 rows from csv |
| M3 | m3_anomaly_evaluation schema | PASS | 2 rows from csv |
| R | month total = service total | PASS | $871,556.53 vs $871,556.53 |
| R | month total = team total | PASS | $871,556.53 |
| R | month total = environment total | PASS | $871,556.53 |
| R | month total = waste-signal total | PASS |  |
| R | environment shares add to 100% | PASS |  |
| R | pricing mix H1 adds to 100% | PASS | 100.0% |
| R | pricing mix H2 adds to 100% | PASS | 100.0% |
| R | 12 months of spend | PASS | 12 months |
| R | processed total vs raw billing (deduplicated, excl. credits) | PASS | raw $866,836.67 vs processed $871,556.53 (+0.54%; gap = 153 missing costs filled during cleaning) |
| UE | transactions match business metrics | PASS | max difference 0 |
| UE | cost per 1k tx = loaded cost / tx x 1000 | PASS |  |
| UE | loaded cost >= direct cost | PASS |  |
| UE | unit costs positive | PASS |  |
| FC | 3 forecast months | PASS | 2026-01, 2026-02, 2026-03 |
| FC | forecast starts after last actual month | PASS |  |
| FC | monthly low <= forecast <= high | PASS |  |
| FC | daily lower_95 <= forecast <= upper_95 | PASS | 90 days |
| FC | daily forecast sums to monthly forecast | PASS |  |
| FC | team forecasts sum to monthly forecast | PASS |  |
| FC | best model beats seasonal-naive baseline | PASS | Linear regression (trend + weekday + festive) 5.52% vs baseline 9.66% |
| AN | anomaly feed non-empty | PASS | 8 flagged days |
| AN | severity matches ratio (Critical > 3x) | PASS |  |
| AN | excess cost = cost - baseline | PASS |  |
| AN | recomputed TP/FP/FN match evaluation table | PASS | TP 8, FP 0, FN 1 |
| AN | every ground-truth incident caught on at least one day | PASS | 7 of 7 incidents |
| AN | missed incident-days | WARN | 2025-08-20 analytics AmazonEC2 |
| D | Streamlit app compiles | PASS | src/dashboard_app.py |
| D | static HTML dashboard builds | PASS | reports/finopsflow_dashboard.html |
| D | streamlit installed | WARN | pip install -r requirements.txt |
| D | plotly installed | WARN | pip install -r requirements.txt |
| D | duckdb installed | WARN | pip install -r requirements.txt |

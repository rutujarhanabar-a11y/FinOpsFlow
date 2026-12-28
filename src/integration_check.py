"""
FinOpsFlow - Member 4: end-to-end integration tests.

Checks that the four modules fit together and that the numbers agree from
raw billing data all the way to the dashboard:

  M1  Member 1 raw files exist and have the expected columns
  M2  Member 2 FOCUS output found in DuckDB / CSV (WARN if not - Member 3 then falls back to raw)
  M3  every Member 3 table exists, is non-empty and has the columns the dashboard reads
  R   reconciliation: totals by month = by service = by team = by environment = raw billing
  UE  transactions in unit economics match Member 1's business metrics
  FC  forecast is complete and internally consistent
  AN  anomaly feed agrees with the ground truth and with Member 3's evaluation table
  D   both dashboards build

Writes reports/integration_test_report.md and reports/integration_test_results.csv.
Exit code is 1 if any check FAILS (WARNs do not fail the run).

Run from the project root:
    python src/integration_check.py
"""
import py_compile
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dashboard_data as dd  # noqa: E402

RESULTS = []


def check(cid, name, ok, detail="", warn_only=False):
    status = "PASS" if ok else ("WARN" if warn_only else "FAIL")
    RESULTS.append({"id": cid, "check": name, "status": status, "detail": detail})
    print(f"[{status}] {cid} {name}" + (f" - {detail}" if detail else ""))
    return ok


def close(a, b, rel=1e-6):
    return abs(a - b) <= rel * max(abs(a), abs(b), 1)


# ---------------- M1: raw data ----------------
def check_member1():
    files = {
        "cloud_billing_raw.csv": ["usage_date", "product_code", "tag_team", "tag_env", "pricing_model", "unblended_cost"],
        "business_metrics.csv": ["date", "product", "transactions", "active_users"],
        "anomaly_ground_truth.csv": ["date", "team", "service", "multiplier", "root_cause"],
    }
    for f, cols in files.items():
        p = dd.RAW / f
        if not check("M1", f"{f} present", p.exists(), str(p.relative_to(dd.ROOT))):
            continue
        df = pd.read_csv(p, nrows=5)
        missing = [c for c in cols if c not in df.columns]
        check("M1", f"{f} columns", not missing, f"missing {missing}" if missing else f"{len(df.columns)} columns")


# ---------------- M2: processed FOCUS data ----------------
def check_member2():
    found = None
    if dd.DB_PATH.exists():
        try:
            import duckdb
            con = duckdb.connect(str(dd.DB_PATH), read_only=True)
            names = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
            for t in ("focus_billing", "billing_focus", "focus", "billing_clean"):
                if t in names:
                    n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                    found = f"DuckDB table {t} ({n:,} rows)"
                    break
            con.close()
        except ImportError:
            pass
    if not found:
        for f in ("focus_billing.csv", "billing_focus.csv", "cleaned_billing.csv"):
            p = dd.PROC / f
            if p.exists():
                found = f"CSV {p.relative_to(dd.ROOT)}"
                break
    check("M2", "Member 2 FOCUS dataset available", bool(found),
          found or "not found - Member 3 used its raw-data fallback; add Member 2's "
                   "data/finopsflow.duckdb (table focus_billing) and re-run", warn_only=True)


# ---------------- M3: analytics tables ----------------
def check_member3():
    tables = {}
    for name, cols in dd.M3_TABLES.items():
        try:
            df, src = dd.load_table(name)
        except FileNotFoundError as e:
            check("M3", f"m3_{name} present", False, str(e))
            continue
        missing = [c for c in cols if c not in df.columns]
        ok = not missing and len(df) > 0
        check("M3", f"m3_{name} schema", ok,
              f"missing {missing}" if missing else f"{len(df):,} rows from {src}")
        tables[name] = df
    return tables


# ---------------- R: reconciliation ----------------
def check_reconciliation(t):
    total = t["monthly_spend"]["total_cost"].sum()
    by_svc = t["spend_by_service"].drop(columns="month").sum().sum()
    by_team = t["spend_by_team"].drop(columns="month").sum().sum()
    by_env = t["spend_by_env"]["cost"].sum()
    waste = dict(zip(t["waste_signals"]["metric"], t["waste_signals"]["value"]))
    check("R", "month total = service total", close(total, by_svc), f"${total:,.2f} vs ${by_svc:,.2f}")
    check("R", "month total = team total", close(total, by_team), f"${by_team:,.2f}")
    check("R", "month total = environment total", close(total, by_env), f"${by_env:,.2f}")
    if "Total usage cost (USD)" in waste:
        check("R", "month total = waste-signal total", close(total, waste["Total usage cost (USD)"]))
    check("R", "environment shares add to 100%", close(t["spend_by_env"]["share_pct"].sum(), 100, 1e-3))
    for half in ("H1_share_pct", "H2_share_pct"):
        s = t["pricing_mix"][half].sum()
        check("R", f"pricing mix {half[:2]} adds to 100%", abs(s - 100) < 0.5, f"{s:.1f}%")
    check("R", "12 months of spend", len(t["monthly_spend"]) == 12, f"{len(t['monthly_spend'])} months")

    raw_p = dd.RAW / "cloud_billing_raw.csv"
    if raw_p.exists():
        raw = pd.read_csv(raw_p).drop_duplicates()
        raw_total = raw.loc[raw["unblended_cost"] > 0, "unblended_cost"].sum()
        diff = (total / raw_total - 1) * 100
        check("R", "processed total vs raw billing (deduplicated, excl. credits)", abs(diff) < 1.0,
              f"raw ${raw_total:,.2f} vs processed ${total:,.2f} ({diff:+.2f}%; "
              f"gap = {raw['unblended_cost'].isna().sum()} missing costs filled during cleaning)")


# ---------------- UE: unit economics ----------------
def check_unit_economics(t):
    bm_p = dd.RAW / "business_metrics.csv"
    ue = t["unit_economics_monthly"]
    if bm_p.exists():
        bm = pd.read_csv(bm_p, parse_dates=["date"])
        bm["month"] = bm["date"].dt.to_period("M").astype(str)
        agg = bm.groupby(["month", "product"])["transactions"].sum().rename("bm_tx").reset_index()
        m = ue.merge(agg, left_on=["month", "team"], right_on=["month", "product"], how="left")
        gap = (m["transactions"] - m["bm_tx"]).abs().max()
        check("UE", "transactions match business metrics", m["bm_tx"].notna().all() and gap == 0,
              f"max difference {gap}")
    recompute = ue["loaded_cost"] / ue["transactions"] * 1000
    check("UE", "cost per 1k tx = loaded cost / tx x 1000",
          ((recompute - ue["cost_per_1k_tx"]).abs() < 1e-9).all())
    check("UE", "loaded cost >= direct cost", (ue["loaded_cost"] >= ue["direct_cost"] - 1e-9).all())
    check("UE", "unit costs positive", (ue[["cost_per_1k_tx", "cost_per_active_user"]] > 0).all().all())


# ---------------- FC: forecast ----------------
def check_forecast(t):
    fm, fd, fb = t["forecast_monthly"], t["forecast_daily"], t["forecast_by_team"]
    check("FC", "3 forecast months", len(fm) == 3, ", ".join(fm["month"]))
    check("FC", "forecast starts after last actual month",
          fm["month"].min() > t["monthly_spend"]["month"].max())
    check("FC", "monthly low <= forecast <= high",
          ((fm["low_estimate"] <= fm["forecast_cost"]) & (fm["forecast_cost"] <= fm["high_estimate"])).all())
    check("FC", "daily lower_95 <= forecast <= upper_95",
          ((fd["lower_95"] <= fd["forecast_cost"]) & (fd["forecast_cost"] <= fd["upper_95"])).all(),
          f"{len(fd)} days")
    daily_m = fd.groupby(fd["date"].dt.to_period("M").astype(str))["forecast_cost"].sum()
    check("FC", "daily forecast sums to monthly forecast",
          all(close(daily_m.get(m, 0), v, 1e-4) for m, v in zip(fm["month"], fm["forecast_cost"])))
    team_m = fb.groupby("month")["forecast_cost"].sum()
    check("FC", "team forecasts sum to monthly forecast",
          all(close(team_m.get(m, 0), v, 1e-4) for m, v in zip(fm["month"], fm["forecast_cost"])))
    best = t["forecast_evaluation"].sort_values("MAPE_pct").iloc[0]
    base = t["forecast_evaluation"][t["forecast_evaluation"]["model"].str.contains("naive", case=False)]
    if len(base):
        check("FC", "best model beats seasonal-naive baseline",
              best["MAPE_pct"] < base["MAPE_pct"].iloc[0],
              f"{best['model']} {best['MAPE_pct']:.2f}% vs baseline {base['MAPE_pct'].iloc[0]:.2f}%")


# ---------------- AN: anomalies ----------------
def check_anomalies(t):
    an = t["anomalies_detected"]
    live = an[an["flag_robust_z"]]
    check("AN", "anomaly feed non-empty", len(live) > 0, f"{len(live)} flagged days")
    sev_ok = live.apply(lambda r: (r["severity"] == "Critical") == (r["ratio"] > 3), axis=1).all()
    check("AN", "severity matches ratio (Critical > 3x)", bool(sev_ok))
    check("AN", "excess cost = cost - baseline",
          ((live["cost"] - live["baseline"] - live["excess_cost"]).abs() < 1e-6).all())
    gt_p = dd.RAW / "anomaly_ground_truth.csv"
    if gt_p.exists():
        gt = pd.read_csv(gt_p, parse_dates=["date"])
        key = lambda df: set(zip(df["date"].dt.strftime("%Y-%m-%d"), df["team"], df["service"]))
        g, f = key(gt), key(live)
        tp, fp, fn = len(g & f), len(f - g), len(g - f)
        ev = t["anomaly_evaluation"].iloc[0]
        check("AN", "recomputed TP/FP/FN match evaluation table",
              (tp, fp, fn) == (int(ev["true_pos"]), int(ev["false_pos"]), int(ev["false_neg"])),
              f"TP {tp}, FP {fp}, FN {fn}")
        incidents = {cause: bool(key(grp) & f) for cause, grp in gt.groupby("root_cause")}
        missed = [c for c, hit in incidents.items() if not hit]
        check("AN", "every ground-truth incident caught on at least one day", not missed,
              f"{sum(incidents.values())} of {len(incidents)} incidents" + (f"; missed {missed}" if missed else ""))
        if fn:
            check("AN", "missed incident-days", False, ", ".join(f"{d} {tm} {s}" for d, tm, s in sorted(g - f)),
                  warn_only=True)


# ---------------- D: dashboards ----------------
def check_dashboards():
    src = Path(__file__).resolve().parent
    try:
        py_compile.compile(str(src / "dashboard_app.py"), doraise=True)
        check("D", "Streamlit app compiles", True, "src/dashboard_app.py")
    except py_compile.PyCompileError as e:
        check("D", "Streamlit app compiles", False, str(e))
    try:
        import build_static_dashboard as bsd
        bsd.main()
        out = bsd.OUT
        check("D", "static HTML dashboard builds", out.exists() and out.stat().st_size > 10_000,
              str(out.relative_to(dd.ROOT)))
    except Exception as e:  # noqa: BLE001
        check("D", "static HTML dashboard builds", False, repr(e))
    for mod in ("streamlit", "plotly", "duckdb"):
        try:
            __import__(mod)
            check("D", f"{mod} installed", True)
        except ImportError:
            check("D", f"{mod} installed", False, "pip install -r requirements.txt", warn_only=True)


def write_report():
    df = pd.DataFrame(RESULTS)
    dd.REPORTS.mkdir(parents=True, exist_ok=True)
    df.to_csv(dd.REPORTS / "integration_test_results.csv", index=False)
    counts = df["status"].value_counts().to_dict()
    lines = [
        "# FinOpsFlow – Integration Test Report",
        "",
        f"Run: {datetime.now():%Y-%m-%d %H:%M}  ",
        f"Result: **{counts.get('PASS', 0)} passed, {counts.get('WARN', 0)} warnings, {counts.get('FAIL', 0)} failed**",
        "",
        "| ID | Check | Status | Detail |",
        "|---|---|---|---|",
    ]
    for r in RESULTS:
        lines.append(f"| {r['id']} | {r['check']} | {r['status']} | {str(r['detail']).replace('|', '/')} |")
    (dd.REPORTS / "integration_test_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n{counts.get('PASS', 0)} passed, {counts.get('WARN', 0)} warnings, {counts.get('FAIL', 0)} failed")
    print(f"Report: {dd.REPORTS / 'integration_test_report.md'}")
    return counts.get("FAIL", 0)


def main():
    check_member1()
    check_member2()
    t = check_member3()
    if len(t) == len(dd.M3_TABLES):
        t = {k: v for k, v in dd.load_all()[0].items()}
        check_reconciliation(t)
        check_unit_economics(t)
        check_forecast(t)
        check_anomalies(t)
    check_dashboards()
    return write_report()


if __name__ == "__main__":
    sys.exit(1 if main() else 0)

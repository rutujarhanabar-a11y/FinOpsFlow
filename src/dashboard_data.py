"""
FinOpsFlow - Member 4: shared data layer for the dashboard.

Loads every table the dashboard needs, in this order:
  1. DuckDB file data/finopsflow.duckdb (m3_* tables written by Member 3,
     focus_billing written by Member 2) - if duckdb is installed and the file exists
  2. CSV files in data/processed/ (m3_*.csv)
Member 1's raw files (business metrics, anomaly ground truth) are read from data/raw/.

Both the Streamlit app (dashboard_app.py) and the static HTML export
(build_static_dashboard.py) use this module, so they always show the same numbers.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
DB_PATH = ROOT / "data" / "finopsflow.duckdb"

# table name -> required columns (used by the loader and by integration_check.py)
M3_TABLES = {
    "monthly_spend": ["month", "total_cost", "mom_change_pct"],
    "spend_by_service": ["month"],
    "spend_by_team": ["month"],
    "spend_by_env": ["env", "cost", "share_pct"],
    "pricing_mix": ["pricing_model", "H1_share_pct", "H2_share_pct"],
    "waste_signals": ["metric", "value"],
    "unit_economics_monthly": ["month", "team", "loaded_cost", "transactions",
                               "avg_daily_active_users", "cost_per_1k_tx", "cost_per_active_user"],
    "unit_economics_daily": ["date", "team", "loaded_cost", "transactions", "cost_per_1k_tx"],
    "forecast_daily": ["date", "forecast_cost", "lower_95", "upper_95"],
    "forecast_monthly": ["month", "forecast_cost", "low_estimate", "high_estimate"],
    "forecast_by_team": ["month", "team", "forecast_cost"],
    "forecast_holdout": ["date", "actual"],
    "forecast_evaluation": ["model", "MAE_usd_per_day", "MAPE_pct", "quarter_total_error_pct"],
    "anomalies_detected": ["date", "team", "service", "cost", "baseline", "ratio",
                           "excess_cost", "severity", "flag_robust_z", "root_cause"],
    "anomaly_evaluation": ["method", "true_pos", "false_pos", "false_neg", "precision", "recall", "f1"],
}

SEVERITY_ORDER = ["Critical", "High", "Medium"]


def _from_duckdb(name):
    if not DB_PATH.exists():
        return None
    try:
        import duckdb
    except ImportError:
        return None
    try:
        con = duckdb.connect(str(DB_PATH), read_only=True)
        try:
            return con.execute(f"SELECT * FROM {name}").df()
        finally:
            con.close()
    except Exception:
        return None


def load_table(name):
    """Load one m3_* table (name without the prefix). Returns (DataFrame, source)."""
    df = _from_duckdb(f"m3_{name}")
    source = "duckdb"
    if df is None:
        p = PROC / f"m3_{name}.csv"
        if not p.exists():
            raise FileNotFoundError(
                f"{p} not found. Run Member 3's pipeline first: python src/analytics_ml.py")
        df = pd.read_csv(p)
        source = "csv"
    return _tidy(name, df), source


def _to_bool(s):
    if s.dtype == bool:
        return s
    return s.astype(str).str.strip().str.lower().isin(["true", "1", "yes"])


def _tidy(name, df):
    df = df.copy()
    for col in ("date",):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col])
    if "month" in df.columns:
        df["month"] = pd.to_datetime(df["month"].astype(str).str[:7]).dt.to_period("M").astype(str)
    for col in ("flag_robust_z", "flag_iforest", "is_true_anomaly"):
        if col in df.columns:
            df[col] = _to_bool(df[col])
    if "root_cause" in df.columns:
        df["root_cause"] = df["root_cause"].fillna("")
    return df


def load_all():
    """Load every table. Returns (dict of DataFrames, dict of sources)."""
    tables, sources = {}, {}
    for name in M3_TABLES:
        tables[name], sources[name] = load_table(name)
    gt = RAW / "anomaly_ground_truth.csv"
    if gt.exists():
        tables["ground_truth"] = _tidy("ground_truth", pd.read_csv(gt))
        sources["ground_truth"] = "csv"
    return tables, sources


# ---------- derived views used by both dashboards ----------

def kpis(t):
    ms = t["monthly_spend"].sort_values("month")
    waste = dict(zip(t["waste_signals"]["metric"], t["waste_signals"]["value"]))
    fm = t["forecast_monthly"]
    an = t["anomalies_detected"]
    live = an[an["flag_robust_z"]]
    fe = t["forecast_evaluation"].sort_values("MAPE_pct")
    ae = t["anomaly_evaluation"].set_index("method")
    ue = t["unit_economics_monthly"]
    first_m, last_m = ue["month"].min(), ue["month"].max()
    blended_first = ue[ue.month == first_m].loaded_cost.sum() / ue[ue.month == first_m].transactions.sum() * 1000
    blended_last = ue[ue.month == last_m].loaded_cost.sum() / ue[ue.month == last_m].transactions.sum() * 1000
    return {
        "total_spend": float(ms["total_cost"].sum()),
        "first_month": ms["month"].iloc[0],
        "latest_month": ms["month"].iloc[-1],
        "latest_month_spend": float(ms["total_cost"].iloc[-1]),
        "latest_mom_pct": float(ms["mom_change_pct"].iloc[-1]),
        "yoy_growth_pct": float((ms["total_cost"].iloc[-1] / ms["total_cost"].iloc[0] - 1) * 100),
        "forecast_next_q": float(fm["forecast_cost"].sum()),
        "forecast_next_q_low": float(fm["low_estimate"].sum()),
        "forecast_next_q_high": float(fm["high_estimate"].sum()),
        "forecast_months": f"{fm['month'].min()} to {fm['month'].max()}",
        "best_model": fe["model"].iloc[0],
        "best_mape": float(fe["MAPE_pct"].iloc[0]),
        "anomaly_incidents": int(len(live)),
        "anomaly_excess": float(live["excess_cost"].sum()),
        "anomaly_precision": float(ae.iloc[0]["precision"]),
        "anomaly_recall": float(ae.iloc[0]["recall"]),
        "anomaly_f1": float(ae.iloc[0]["f1"]),
        "anomaly_method": ae.index[0],
        "untagged_share_pct": float(waste.get("Untagged share of spend (%)", float("nan"))),
        "idle_nonprod_usd": float(waste.get("Non-prod spend at <25% CPU (USD)", float("nan"))),
        "dev_weekend_usd": float(waste.get("Dev spend on weekends (USD)", float("nan"))),
        "blended_cost_per_1k_first": float(blended_first),
        "blended_cost_per_1k_last": float(blended_last),
        "blended_cost_per_1k_change_pct": float((blended_last / blended_first - 1) * 100),
    }


def long_format(wide, id_col="month", var_name="series", value_name="cost"):
    return wide.melt(id_vars=id_col, var_name=var_name, value_name=value_name)


def anomaly_feed(t):
    an = t["anomalies_detected"]
    live = an[an["flag_robust_z"]].copy()
    live["severity"] = pd.Categorical(live["severity"], SEVERITY_ORDER, ordered=True)
    live = live.sort_values("date", ascending=False)
    cols = ["date", "team", "service", "cost", "baseline", "ratio", "excess_cost", "severity", "root_cause"]
    return live[cols]


def unit_econ_change(t):
    """Per team: first vs latest month cost per 1k tx and per active user."""
    ue = t["unit_economics_monthly"]
    first_m, last_m = ue["month"].min(), ue["month"].max()
    a = ue[ue.month == first_m].set_index("team")
    b = ue[ue.month == last_m].set_index("team")
    out = pd.DataFrame({
        f"cost_per_1k_tx_{first_m}": a["cost_per_1k_tx"],
        f"cost_per_1k_tx_{last_m}": b["cost_per_1k_tx"],
        "change_pct": (b["cost_per_1k_tx"] / a["cost_per_1k_tx"] - 1) * 100,
        f"cost_per_active_user_{last_m}": b["cost_per_active_user"],
    }).reset_index()
    return out


def recommendations(t):
    """Plain-language actions for the dashboard, built from the numbers."""
    k = kpis(t)
    recs = []
    if k["idle_nonprod_usd"] == k["idle_nonprod_usd"]:
        recs.append(("Rightsize idle non-prod resources",
                     f"${k['idle_nonprod_usd']:,.0f} of staging/dev spend ran below 25% CPU."))
    if k["dev_weekend_usd"] == k["dev_weekend_usd"]:
        recs.append(("Schedule dev shut-down at weekends",
                     f"${k['dev_weekend_usd']:,.0f} of dev spend landed on Saturdays and Sundays."))
    pm = t["pricing_mix"].set_index("pricing_model")
    if "OnDemand" in pm.index:
        recs.append(("Extend commitment coverage",
                     f"On-demand is still {pm.loc['OnDemand', 'H2_share_pct']:.0f}% of spend in H2 "
                     f"(down from {pm.loc['OnDemand', 'H1_share_pct']:.0f}% in H1)."))
    if k["untagged_share_pct"] == k["untagged_share_pct"]:
        recs.append(("Enforce tagging at deploy time",
                     f"{k['untagged_share_pct']:.1f}% of spend still cannot be assigned to a team."))
    causes = anomaly_feed(t)["root_cause"].replace("", pd.NA).dropna().unique()
    if len(causes):
        recs.append(("Add budget alerts for repeat incident types",
                     "Detected incidents include: " + "; ".join(causes[:3]) + "."))
    return recs

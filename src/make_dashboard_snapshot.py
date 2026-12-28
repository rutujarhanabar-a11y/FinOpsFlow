"""
FinOpsFlow - Member 4: one-page dashboard snapshot (PNG) for the report and PPT.

    python src/make_dashboard_snapshot.py
Writes reports/figures/05_dashboard_overview.png
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mtick  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dashboard_data as dd  # noqa: E402

TEAM_COLORS = {"search": "#2563eb", "payments": "#16a34a", "analytics": "#d97706"}
SEV_COLORS = {"Critical": "#dc2626", "High": "#f97316", "Medium": "#eab308"}
OUT = dd.REPORTS / "figures" / "05_dashboard_overview.png"


def main():
    t, _ = dd.load_all()
    k = dd.kpis(t)
    fig = plt.figure(figsize=(16, 9), facecolor="white")
    fig.suptitle("FinOpsFlow – Cloud Cost Intelligence Dashboard", fontsize=18, fontweight="bold", x=0.02, ha="left", y=0.975)
    fig.text(0.02, 0.925, f"Billing period {k['first_month']} to {k['latest_month']} · forecast {k['forecast_months']}",
             fontsize=11, color="#6b7280")

    tiles = [
        ("Total spend (12 mo)", f"${k['total_spend']:,.0f}", f"{k['yoy_growth_pct']:+.0f}% Jan→Dec"),
        (f"Spend {k['latest_month']}", f"${k['latest_month_spend']:,.0f}", f"{k['latest_mom_pct']:+.1f}% MoM"),
        ("Cost / 1k transactions", f"${k['blended_cost_per_1k_last']:.3f}", f"{k['blended_cost_per_1k_change_pct']:+.1f}% since Jan"),
        ("Next-quarter forecast", f"${k['forecast_next_q']:,.0f}", f"MAPE {k['best_mape']:.1f}%"),
        ("Anomalies detected", f"{k['anomaly_incidents']} days", f"${k['anomaly_excess']:,.0f} excess · F1 {k['anomaly_f1']:.2f}"),
    ]
    w = 0.96 / len(tiles)
    for i, (label, value, sub) in enumerate(tiles):
        ax = fig.add_axes([0.02 + i * w, 0.76, w - 0.012, 0.13])
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color("#e5e7eb")
        ax.text(0.06, 0.75, label.upper(), fontsize=9, color="#6b7280", transform=ax.transAxes)
        ax.text(0.06, 0.38, value, fontsize=19, fontweight="bold", transform=ax.transAxes)
        ax.text(0.06, 0.12, sub, fontsize=9, color="#374151", transform=ax.transAxes)

    gs = fig.add_gridspec(2, 2, left=0.05, right=0.98, top=0.70, bottom=0.07, hspace=0.45, wspace=0.42)
    usd = mtick.FuncFormatter(lambda v, _: f"${v/1000:,.0f}k")

    ax = fig.add_subplot(gs[0, 0])
    ms, fm = t["monthly_spend"], t["forecast_monthly"]
    ax.bar(ms["month"], ms["total_cost"], color="#2563eb", label="Actual")
    ax.bar(fm["month"], fm["forecast_cost"], color="#93c5fd", label="Forecast",
           yerr=[fm["forecast_cost"] - fm["low_estimate"], fm["high_estimate"] - fm["forecast_cost"]], capsize=3)
    ax.set_title("Monthly spend: actual and forecast", loc="left", fontweight="bold")
    ax.yaxis.set_major_formatter(usd); ax.tick_params(axis="x", rotation=60, labelsize=8); ax.legend(frameon=False)

    ax = fig.add_subplot(gs[0, 1])
    svc = t["spend_by_service"].drop(columns="month").sum().sort_values()
    ax.barh(svc.index, svc.values, color="#2563eb")
    ax.set_title("Spend by service (12 months)", loc="left", fontweight="bold"); ax.xaxis.set_major_formatter(usd)

    ax = fig.add_subplot(gs[1, 0])
    ue = t["unit_economics_monthly"]
    for team, g in ue.groupby("team"):
        ax.plot(g["month"], g["cost_per_1k_tx"], marker="o", ms=3, label=team, color=TEAM_COLORS.get(team))
    ax.set_yscale("log"); ax.set_title("Cost per 1,000 transactions (log scale)", loc="left", fontweight="bold")
    ax.yaxis.set_major_locator(mtick.FixedLocator([0.1, 0.2, 0.5, 1, 2, 5]))
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"${v:.2f}"))
    ax.yaxis.set_minor_formatter(mtick.NullFormatter())
    ax.tick_params(axis="x", rotation=60, labelsize=8); ax.legend(frameon=False, ncol=3)

    ax = fig.add_subplot(gs[1, 1])
    feed = dd.anomaly_feed(t).sort_values("date")
    labels = feed["date"].dt.strftime("%d %b") + " · " + feed["team"] + " " + feed["service"].str.replace("Amazon", "")
    ax.barh(labels, feed["excess_cost"], color=[SEV_COLORS[str(s)] for s in feed["severity"]])
    ax.set_title("Detected anomalies: excess cost (red = Critical)", loc="left", fontweight="bold")
    ax.tick_params(axis="y", labelsize=8)
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"${v:,.0f}"))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=130)
    print(f"[snapshot] wrote {OUT}")


if __name__ == "__main__":
    main()

"""
FinOpsFlow - Member 4: interactive dashboard (Streamlit + Plotly).

Run from the project root:
    streamlit run src/dashboard_app.py

Pages (tabs):
    1. Overview         - KPI tiles, monthly trend, recommendations
    2. Spending         - by service, team, environment, pricing mix, waste signals
    3. Unit economics   - cost per 1,000 transactions and per active user
    4. Forecast         - next-quarter forecast with range, by team, model hold-out test
    5. Anomalies        - live incident feed, severity, excess cost, timeline
    6. Model & data     - model evaluation tables and data-source / integration status
"""
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dashboard_data as dd  # noqa: E402

st.set_page_config(page_title="FinOpsFlow - Cloud Cost Intelligence", page_icon="💰", layout="wide")

TEAM_COLORS = {"search": "#2563eb", "payments": "#16a34a", "analytics": "#d97706",
               "platform": "#7c3aed", "untagged": "#9ca3af"}
SEV_COLORS = {"Critical": "#dc2626", "High": "#f97316", "Medium": "#eab308"}


@st.cache_data(show_spinner="Loading FinOpsFlow data...")
def get_data():
    return dd.load_all()


def money(x, decimals=0):
    return f"${x:,.{decimals}f}"


try:
    T, SOURCES = get_data()
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()

K = dd.kpis(T)

# ---------------- sidebar filters ----------------
st.sidebar.title("FinOpsFlow")
st.sidebar.caption("Cloud Cost Intelligence & Unit Economics Engine")
months = sorted(T["monthly_spend"]["month"].unique())
m_start, m_end = st.sidebar.select_slider("Month range", options=months, value=(months[0], months[-1]))
product_teams = sorted(T["unit_economics_monthly"]["team"].unique())
sel_teams = st.sidebar.multiselect("Product teams", product_teams, default=product_teams)
if not sel_teams:
    sel_teams = product_teams
st.sidebar.divider()
st.sidebar.caption("Data source: " + ("DuckDB" if "duckdb" in SOURCES.values() else "CSV (data/processed)"))
if st.sidebar.button("Reload data"):
    st.cache_data.clear()
    st.rerun()


def in_range(df, col="month"):
    return df[(df[col] >= m_start) & (df[col] <= m_end)]


st.title("FinOpsFlow – Cloud Cost Intelligence Dashboard")
st.caption(f"Billing period {K['first_month']} to {K['latest_month']} · forecast {K['forecast_months']}")

tab_over, tab_spend, tab_unit, tab_fc, tab_anom, tab_model = st.tabs(
    ["Overview", "Spending", "Unit economics", "Forecast", "Anomalies", "Model & data"])

# ---------------- 1. Overview ----------------
with tab_over:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total spend (12 months)", money(K["total_spend"]),
              f"{K['yoy_growth_pct']:+.0f}% Jan→Dec", delta_color="inverse")
    c2.metric(f"Spend in {K['latest_month']}", money(K["latest_month_spend"]),
              f"{K['latest_mom_pct']:+.1f}% vs prev. month", delta_color="inverse")
    c3.metric("Cost per 1,000 transactions", money(K["blended_cost_per_1k_last"], 3),
              f"{K['blended_cost_per_1k_change_pct']:+.1f}% since Jan", delta_color="inverse")
    c4.metric("Next-quarter forecast", money(K["forecast_next_q"]),
              f"range {money(K['forecast_next_q_low'])}–{money(K['forecast_next_q_high'])}", delta_color="off")
    c5.metric("Anomalies detected", f"{K['anomaly_incidents']} days",
              f"{money(K['anomaly_excess'])} excess spend", delta_color="off")

    ms = in_range(T["monthly_spend"])
    fm = T["forecast_monthly"]
    fig = go.Figure()
    fig.add_bar(x=ms["month"], y=ms["total_cost"], name="Actual", marker_color="#2563eb")
    fig.add_bar(x=fm["month"], y=fm["forecast_cost"], name="Forecast", marker_color="#93c5fd",
                error_y=dict(type="data", symmetric=False,
                             array=fm["high_estimate"] - fm["forecast_cost"],
                             arrayminus=fm["forecast_cost"] - fm["low_estimate"]))
    fig.update_layout(title="Monthly cloud spend: actual and forecast", yaxis_title="USD",
                      height=400, legend=dict(orientation="h", y=1.1))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Recommended actions")
    for title, detail in dd.recommendations(T):
        st.markdown(f"**{title}** — {detail}")

# ---------------- 2. Spending ----------------
with tab_spend:
    left, right = st.columns(2)
    svc = dd.long_format(in_range(T["spend_by_service"]), var_name="service")
    fig = px.bar(svc, x="month", y="cost", color="service", title="Monthly spend by service")
    fig.update_layout(yaxis_title="USD", height=420)
    left.plotly_chart(fig, use_container_width=True)

    team = dd.long_format(in_range(T["spend_by_team"]), var_name="team")
    fig = px.bar(team, x="month", y="cost", color="team", color_discrete_map=TEAM_COLORS,
                 title="Monthly spend by team (direct cost)")
    fig.update_layout(yaxis_title="USD", height=420)
    right.plotly_chart(fig, use_container_width=True)

    left, mid, right = st.columns(3)
    env = T["spend_by_env"]
    fig = px.pie(env, names="env", values="cost", hole=0.5, title="Spend by environment")
    left.plotly_chart(fig, use_container_width=True)

    pm = T["pricing_mix"].melt(id_vars="pricing_model", var_name="half", value_name="share_pct")
    pm["half"] = pm["half"].str.replace("_share_pct", "")
    fig = px.bar(pm, x="half", y="share_pct", color="pricing_model", barmode="stack",
                 title="Pricing mix: H1 vs H2 (% of spend)")
    fig.update_layout(yaxis_title="% of spend")
    mid.plotly_chart(fig, use_container_width=True)

    totals = in_range(T["spend_by_service"]).drop(columns="month").sum().sort_values()
    fig = px.bar(x=totals.values, y=totals.index, orientation="h", title="Total spend by service (selected months)")
    fig.update_layout(xaxis_title="USD", yaxis_title="")
    right.plotly_chart(fig, use_container_width=True)

    st.subheader("Optimisation and waste signals")
    ws = T["waste_signals"].copy()
    ws["value"] = ws["value"].map(lambda v: f"{v:,.2f}")
    st.dataframe(ws, hide_index=True, use_container_width=True)

# ---------------- 3. Unit economics ----------------
with tab_unit:
    ue = in_range(T["unit_economics_monthly"])
    ue = ue[ue["team"].isin(sel_teams)]
    st.caption("Loaded cost = team's own cost + proportional share of platform and untagged cost.")
    left, right = st.columns(2)
    fig = px.line(ue, x="month", y="cost_per_1k_tx", color="team", markers=True,
                  color_discrete_map=TEAM_COLORS, title="Cost per 1,000 transactions")
    fig.update_layout(yaxis_title="USD per 1k tx")
    left.plotly_chart(fig, use_container_width=True)
    fig = px.line(ue, x="month", y="cost_per_active_user", color="team", markers=True,
                  color_discrete_map=TEAM_COLORS, title="Monthly cost per active user")
    fig.update_layout(yaxis_title="USD per user")
    right.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)
    fig = px.bar(ue, x="month", y="loaded_cost", color="team", color_discrete_map=TEAM_COLORS,
                 title="Loaded cost by team")
    left.plotly_chart(fig, use_container_width=True)
    fig = px.bar(ue, x="month", y="transactions", color="team", color_discrete_map=TEAM_COLORS,
                 title="Transaction volume by team")
    right.plotly_chart(fig, use_container_width=True)

    st.subheader("First vs latest month")
    chg = dd.unit_econ_change(T)
    st.dataframe(chg[chg["team"].isin(sel_teams)].round(3), hide_index=True, use_container_width=True)

    with st.expander("Daily drill-down"):
        team_pick = st.selectbox("Team", sel_teams)
        d = T["unit_economics_daily"]
        d = d[d["team"] == team_pick]
        fig = px.line(d, x="date", y="cost_per_1k_tx", title=f"{team_pick}: daily cost per 1,000 transactions")
        st.plotly_chart(fig, use_container_width=True)

# ---------------- 4. Forecast ----------------
with tab_fc:
    c1, c2, c3 = st.columns(3)
    c1.metric("Forecast next quarter", money(K["forecast_next_q"]))
    c2.metric("Range", f"{money(K['forecast_next_q_low'])} – {money(K['forecast_next_q_high'])}")
    c3.metric("Model", "Linear regression", f"hold-out MAPE {K['best_mape']:.1f}%", delta_color="off")

    hold = T["forecast_holdout"]
    fd = T["forecast_daily"]
    fig = go.Figure()
    fig.add_scatter(x=hold["date"], y=hold["actual"], name="Actual (Oct–Dec 2025)", line=dict(color="#111827"))
    fig.add_scatter(x=fd["date"], y=fd["upper_95"], line=dict(width=0), showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=fd["date"], y=fd["lower_95"], fill="tonexty", fillcolor="rgba(37,99,235,0.18)",
                    line=dict(width=0), name="95% band")
    fig.add_scatter(x=fd["date"], y=fd["forecast_cost"], name="Forecast", line=dict(color="#2563eb"))
    fig.update_layout(title="Daily cost: recent actuals and 90-day forecast", yaxis_title="USD per day", height=420)
    st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)
    fbt = T["forecast_by_team"]
    fig = px.bar(fbt, x="month", y="forecast_cost", color="team", color_discrete_map=TEAM_COLORS,
                 title="Forecast by team")
    left.plotly_chart(fig, use_container_width=True)

    hl = hold.melt(id_vars="date", var_name="series", value_name="cost")
    fig = px.line(hl, x="date", y="cost", color="series",
                  title="Hold-out test (trained Jan–Sep, tested Oct–Dec)")
    fig.update_layout(legend=dict(orientation="h", y=-0.25))
    right.plotly_chart(fig, use_container_width=True)

    st.subheader("Monthly forecast table")
    st.dataframe(T["forecast_monthly"].round(0), hide_index=True, use_container_width=True)

# ---------------- 5. Anomalies ----------------
with tab_anom:
    feed = dd.anomaly_feed(T)
    feed = feed[feed["date"].dt.strftime("%Y-%m").between(m_start, m_end)]
    c1, c2, c3 = st.columns(3)
    c1.metric("Anomalous days", len(feed))
    c2.metric("Excess spend", money(feed["excess_cost"].sum()))
    c3.metric("Critical (> 3× normal)", int((feed["severity"] == "Critical").sum()))

    fig = px.scatter(feed, x="date", y="excess_cost", size="ratio", color="severity",
                     color_discrete_map=SEV_COLORS, hover_data=["team", "service", "root_cause"],
                     title="Anomaly timeline (bubble size = times normal)")
    fig.update_layout(yaxis_title="Excess cost (USD)", height=380)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Incident feed")
    show = feed.copy()
    show["date"] = show["date"].dt.date
    show["severity"] = show["severity"].astype(str)
    st.dataframe(show.round(2), hide_index=True, use_container_width=True,
                 column_config={"ratio": st.column_config.NumberColumn("times normal", format="%.2f×")})

    with st.expander("All candidates (including Isolation Forest flags)"):
        allc = T["anomalies_detected"].copy()
        allc["date"] = allc["date"].dt.date
        st.dataframe(allc.round(2), hide_index=True, use_container_width=True)

# ---------------- 6. Model & data ----------------
with tab_model:
    left, right = st.columns(2)
    left.subheader("Forecast models (hold-out)")
    left.dataframe(T["forecast_evaluation"].round(2), hide_index=True, use_container_width=True)
    right.subheader("Anomaly detectors vs ground truth")
    right.dataframe(T["anomaly_evaluation"].round(2), hide_index=True, use_container_width=True)

    st.subheader("Data sources and integration status")
    status = pd.DataFrame([{"table": f"m3_{k}" if k != "ground_truth" else "anomaly_ground_truth",
                            "source": v, "rows": len(T[k])} for k, v in SOURCES.items()])
    st.dataframe(status, hide_index=True, use_container_width=True)
    rep = dd.REPORTS / "integration_test_report.md"
    if rep.exists():
        with st.expander("Latest integration test report"):
            st.markdown(rep.read_text(encoding="utf-8"))
    else:
        st.info("Run `python src/integration_check.py` to produce the integration test report.")

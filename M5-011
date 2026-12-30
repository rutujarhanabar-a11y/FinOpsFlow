"""
FinOpsFlow - Member 4: static HTML dashboard export.

Builds reports/finopsflow_dashboard.html - a single file that opens in any browser
(charts via Chart.js from a CDN). Useful for the demo, the report and for
reviewers who don't have Python. Same numbers as the Streamlit app because both
use dashboard_data.py.

Run from the project root:
    python src/build_static_dashboard.py
"""
import json
import sys
from datetime import datetime
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dashboard_data as dd  # noqa: E402

OUT = dd.REPORTS / "finopsflow_dashboard.html"
PALETTE = ["#2563eb", "#16a34a", "#d97706", "#7c3aed", "#dc2626", "#0891b2", "#9ca3af"]
TEAM_COLORS = {"search": "#2563eb", "payments": "#16a34a", "analytics": "#d97706",
               "platform": "#7c3aed", "untagged": "#9ca3af"}


def r(x, n=2):
    return None if x != x else round(float(x), n)


def stacked(wide, colors=None):
    labels = wide["month"].tolist()
    ds = []
    for i, c in enumerate([c for c in wide.columns if c != "month"]):
        ds.append({"label": c, "data": [r(v) for v in wide[c]], "stack": "s",
                   "backgroundColor": (colors or {}).get(c, PALETTE[i % len(PALETTE)])})
    return {"labels": labels, "datasets": ds}


def build_payload(t):
    k = dd.kpis(t)
    ms, fm = t["monthly_spend"], t["forecast_monthly"]
    months = ms["month"].tolist() + fm["month"].tolist()
    n_a, n_f = len(ms), len(fm)
    trend = {"labels": months, "datasets": [
        {"label": "Actual", "data": [r(v) for v in ms["total_cost"]] + [None] * n_f, "backgroundColor": "#2563eb"},
        {"label": "Forecast", "data": [None] * n_a + [r(v) for v in fm["forecast_cost"]], "backgroundColor": "#93c5fd"},
    ]}

    ue = t["unit_economics_monthly"]
    teams = sorted(ue["team"].unique())

    def ue_lines(col):
        return {"labels": sorted(ue["month"].unique()), "datasets": [
            {"label": tm, "data": [r(v, 4) for v in ue[ue.team == tm].sort_values("month")[col]],
             "borderColor": TEAM_COLORS.get(tm), "backgroundColor": TEAM_COLORS.get(tm), "tension": 0.25}
            for tm in teams]}

    hold, fd = t["forecast_holdout"], t["forecast_daily"]
    dates = [d.strftime("%Y-%m-%d") for d in hold["date"]] + [d.strftime("%Y-%m-%d") for d in fd["date"]]
    pad_h, pad_f = [None] * len(hold), [None] * len(fd)
    fc = {"labels": dates, "datasets": [
        {"label": "Actual", "data": [r(v) for v in hold["actual"]] + pad_f, "borderColor": "#111827", "pointRadius": 0},
        {"label": "Upper 95%", "data": pad_h + [r(v) for v in fd["upper_95"]], "borderColor": "rgba(37,99,235,0)",
         "backgroundColor": "rgba(37,99,235,0.15)", "fill": "+1", "pointRadius": 0},
        {"label": "Lower 95%", "data": pad_h + [r(v) for v in fd["lower_95"]], "borderColor": "rgba(37,99,235,0)",
         "pointRadius": 0},
        {"label": "Forecast", "data": pad_h + [r(v) for v in fd["forecast_cost"]], "borderColor": "#2563eb", "pointRadius": 0},
    ]}

    env = t["spend_by_env"]
    pm = t["pricing_mix"]
    feed = dd.anomaly_feed(t)
    anomalies = [{"date": row.date.strftime("%Y-%m-%d"), "team": row.team, "service": row.service,
                  "cost": r(row.cost), "baseline": r(row.baseline), "ratio": r(row.ratio),
                  "excess": r(row.excess_cost), "severity": str(row.severity), "cause": row.root_cause}
                 for row in feed.itertuples()]
    return {
        "kpi": {key: (r(v, 4) if isinstance(v, float) else v) for key, v in k.items()},
        "trend": trend,
        "service": stacked(t["spend_by_service"]),
        "team": stacked(t["spend_by_team"], TEAM_COLORS),
        "env": {"labels": env["env"].tolist(), "datasets": [{"data": [r(v) for v in env["cost"]],
                                                              "backgroundColor": PALETTE[:len(env)]}]},
        "pricing": {"labels": ["H1", "H2"], "datasets": [
            {"label": p, "data": [r(a, 1), r(b, 1)], "stack": "s", "backgroundColor": PALETTE[i]}
            for i, (p, a, b) in enumerate(zip(pm["pricing_model"], pm["H1_share_pct"], pm["H2_share_pct"]))]},
        "ue_tx": ue_lines("cost_per_1k_tx"),
        "ue_user": ue_lines("cost_per_active_user"),
        "forecast": fc,
        "fc_team": {"labels": sorted(t["forecast_by_team"]["month"].unique()), "datasets": [
            {"label": tm, "stack": "s", "backgroundColor": TEAM_COLORS.get(tm, PALETTE[i]),
             "data": [r(v) for v in g.sort_values("month")["forecast_cost"]]}
            for i, (tm, g) in enumerate(t["forecast_by_team"].groupby("team"))]},
        "anomalies": anomalies,
        "fc_eval": t["forecast_evaluation"].round(2).to_dict("records"),
        "an_eval": t["anomaly_evaluation"].round(2).to_dict("records"),
        "unit_change": dd.unit_econ_change(t).round(3).to_dict("records"),
        "waste": t["waste_signals"].round(2).to_dict("records"),
        "recs": dd.recommendations(t),
    }


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>FinOpsFlow – Cloud Cost Intelligence Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
:root{--bg:#f6f7f9;--card:#fff;--ink:#111827;--muted:#6b7280;--line:#e5e7eb;--accent:#2563eb}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink)}
header{background:#0f172a;color:#fff;padding:20px 28px}header h1{margin:0;font-size:22px}header p{margin:4px 0 0;color:#cbd5e1;font-size:13px}
nav{display:flex;gap:4px;padding:0 28px;background:#0f172a;flex-wrap:wrap}
nav button{background:none;border:0;color:#cbd5e1;padding:10px 14px;font-size:14px;cursor:pointer;border-bottom:3px solid transparent}
nav button.on{color:#fff;border-color:#60a5fa}
main{padding:20px 28px;max-width:1400px;margin:auto}.page{display:none}.page.on{display:block}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin-bottom:18px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.kpi .l{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.03em}.kpi .v{font-size:24px;font-weight:650;margin-top:4px}
.kpi .d{font-size:12px;margin-top:4px;color:var(--muted)}.good{color:#16a34a!important}.bad{color:#dc2626!important}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:16px;margin-bottom:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px}
.card h3{margin:0 0 10px;font-size:15px}.chart{position:relative;height:300px}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line)}
th{color:var(--muted);font-weight:600;background:#fafafa}td.n{text-align:right;font-variant-numeric:tabular-nums}
.sev{padding:2px 8px;border-radius:10px;font-size:12px;color:#fff}.Critical{background:#dc2626}.High{background:#f97316}.Medium{background:#ca8a04}
.rec{padding:10px 0;border-bottom:1px solid var(--line)}.rec:last-child{border:0}.rec b{display:block}
footer{color:var(--muted);font-size:12px;text-align:center;padding:20px}
</style></head><body>
<header><h1>FinOpsFlow – Cloud Cost Intelligence Dashboard</h1>
<p id="sub"></p></header>
<nav id="nav"></nav>
<main>
<section class="page" id="overview">
  <div class="kpis" id="kpis"></div>
  <div class="grid"><div class="card"><h3>Monthly cloud spend: actual and forecast</h3><div class="chart"><canvas id="c_trend"></canvas></div></div>
  <div class="card"><h3>Recommended actions</h3><div id="recs"></div></div></div>
</section>
<section class="page" id="spending">
  <div class="grid"><div class="card"><h3>Monthly spend by service</h3><div class="chart"><canvas id="c_service"></canvas></div></div>
  <div class="card"><h3>Monthly spend by team</h3><div class="chart"><canvas id="c_team"></canvas></div></div></div>
  <div class="grid"><div class="card"><h3>Spend by environment</h3><div class="chart"><canvas id="c_env"></canvas></div></div>
  <div class="card"><h3>Pricing mix H1 vs H2 (% of spend)</h3><div class="chart"><canvas id="c_pricing"></canvas></div></div>
  <div class="card"><h3>Optimisation and waste signals</h3><table id="t_waste"></table></div></div>
</section>
<section class="page" id="unit">
  <div class="grid"><div class="card"><h3>Cost per 1,000 transactions (USD)</h3><div class="chart"><canvas id="c_ue_tx"></canvas></div></div>
  <div class="card"><h3>Monthly cost per active user (USD)</h3><div class="chart"><canvas id="c_ue_user"></canvas></div></div></div>
  <div class="card"><h3>First vs latest month</h3><table id="t_unit"></table></div>
</section>
<section class="page" id="forecast">
  <div class="kpis" id="kpis_fc"></div>
  <div class="grid"><div class="card"><h3>Daily cost: recent actuals and 90-day forecast (95% band)</h3><div class="chart"><canvas id="c_fc"></canvas></div></div>
  <div class="card"><h3>Forecast by team</h3><div class="chart"><canvas id="c_fc_team"></canvas></div></div></div>
</section>
<section class="page" id="anomalies">
  <div class="kpis" id="kpis_an"></div>
  <div class="card"><h3>Incident feed (robust rolling z-score detector)</h3><table id="t_anom"></table></div>
</section>
<section class="page" id="models">
  <div class="grid"><div class="card"><h3>Forecast models – hold-out Oct–Dec</h3><table id="t_fc_eval"></table></div>
  <div class="card"><h3>Anomaly detectors vs ground truth</h3><table id="t_an_eval"></table></div></div>
</section>
</main>
<footer id="foot"></footer>
<script>
const D = __DATA__;
const K = D.kpi;
const $ = id => document.getElementById(id);
const usd = (v, d=0) => v==null ? '–' : '$' + Number(v).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
const pct = v => (v>0?'+':'') + Number(v).toFixed(1) + '%';
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const pages = [['overview','Overview'],['spending','Spending'],['unit','Unit economics'],['forecast','Forecast'],['anomalies','Anomalies'],['models','Model evaluation']];
pages.forEach(([id,label],i)=>{const b=document.createElement('button');b.textContent=label;b.onclick=()=>show(id);b.dataset.id=id;$('nav').appendChild(b);});
function show(id){document.querySelectorAll('.page').forEach(p=>p.classList.toggle('on',p.id===id));document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('on',b.dataset.id===id));}
show('overview');
$('sub').textContent = `Billing period ${K.first_month} to ${K.latest_month} · Forecast ${K.forecast_months} · Generated __GEN__`;
$('foot').textContent = 'FinOpsFlow · Member 4 dashboard & integration · data: Member 1 (raw), Member 2 (FOCUS/DuckDB), Member 3 (analytics & ML)';
function kpi(el, items){$(el).innerHTML = items.map(([l,v,d,cls])=>`<div class="kpi"><div class="l">${l}</div><div class="v">${v}</div><div class="d ${cls||''}">${d||''}</div></div>`).join('');}
kpi('kpis',[
 ['Total spend (12 months)', usd(K.total_spend), pct(K.yoy_growth_pct)+' Jan→Dec monthly', 'bad'],
 ['Spend in '+K.latest_month, usd(K.latest_month_spend), pct(K.latest_mom_pct)+' vs previous month', K.latest_mom_pct<0?'good':'bad'],
 ['Cost per 1,000 transactions', usd(K.blended_cost_per_1k_last,3), pct(K.blended_cost_per_1k_change_pct)+' since Jan', K.blended_cost_per_1k_change_pct<0?'good':'bad'],
 ['Next-quarter forecast', usd(K.forecast_next_q), usd(K.forecast_next_q_low)+' – '+usd(K.forecast_next_q_high)],
 ['Anomalies detected', K.anomaly_incidents+' days', usd(K.anomaly_excess)+' excess spend'],
]);
kpi('kpis_fc',[
 ['Forecast '+K.forecast_months, usd(K.forecast_next_q), 'range '+usd(K.forecast_next_q_low)+' – '+usd(K.forecast_next_q_high)],
 ['Best model', 'Linear regression', 'hold-out MAPE '+K.best_mape.toFixed(1)+'%'],
]);
kpi('kpis_an',[
 ['Anomalous days', K.anomaly_incidents, K.anomaly_method],
 ['Excess spend', usd(K.anomaly_excess), 'above each series\' 14-day baseline'],
 ['Precision / Recall', K.anomaly_precision.toFixed(2)+' / '+K.anomaly_recall.toFixed(2), 'F1 '+K.anomaly_f1.toFixed(2)+' vs ground truth'],
]);
$('recs').innerHTML = D.recs.map(([t,d])=>`<div class="rec"><b>${esc(t)}</b>${esc(d)}</div>`).join('');
function table(el, rows, cols){
  $(el).innerHTML = '<tr>'+cols.map(c=>`<th>${esc(c[1])}</th>`).join('')+'</tr>' +
    rows.map(r=>'<tr>'+cols.map(([k,_,f])=>{const v=r[k];return typeof v==='number'?`<td class="n">${f?f(v):v.toLocaleString()}</td>`:`<td>${f?f(v):esc(v)}</td>`}).join('')+'</tr>').join('');
}
table('t_waste', D.waste, [['metric','Metric'],['value','Value',v=>v.toLocaleString('en-US',{maximumFractionDigits:2})]]);
const uc = D.unit_change, ucols = Object.keys(uc[0]);
table('t_unit', uc, ucols.map(c=>[c, c.replace(/_/g,' '), c==='change_pct'?pct:undefined]));
table('t_anom', D.anomalies, [['date','Date'],['team','Team'],['service','Service'],['cost','Cost',v=>usd(v,2)],['baseline','Baseline',v=>usd(v,2)],
  ['ratio','× normal',v=>v.toFixed(2)+'×'],['excess','Excess',v=>usd(v,2)],['severity','Severity',v=>`<span class="sev ${esc(v)}">${esc(v)}</span>`],['cause','Root cause']]);
table('t_fc_eval', D.fc_eval, Object.keys(D.fc_eval[0]).map(c=>[c,c.replace(/_/g,' ')]));
table('t_an_eval', D.an_eval, Object.keys(D.an_eval[0]).map(c=>[c,c.replace(/_/g,' ')]));
const money = {ticks:{callback:v=>'$'+Number(v).toLocaleString()}};
const base = {responsive:true,maintainAspectRatio:false,plugins:{legend:{position:'bottom',labels:{boxWidth:12}}}};
const stack = {...base,scales:{x:{stacked:true},y:{stacked:true,...money}}};
new Chart($('c_trend'),{type:'bar',data:D.trend,options:{...base,scales:{x:{stacked:true},y:{stacked:true,...money}}}});
new Chart($('c_service'),{type:'bar',data:D.service,options:stack});
new Chart($('c_team'),{type:'bar',data:D.team,options:stack});
new Chart($('c_env'),{type:'doughnut',data:D.env,options:base});
new Chart($('c_pricing'),{type:'bar',data:D.pricing,options:{...base,scales:{x:{stacked:true},y:{stacked:true,max:100}}}});
new Chart($('c_ue_tx'),{type:'line',data:D.ue_tx,options:{...base,scales:{y:{type:'logarithmic'}}}});
new Chart($('c_ue_user'),{type:'line',data:D.ue_user,options:{...base,scales:{y:{type:'logarithmic'}}}});
new Chart($('c_fc'),{type:'line',data:D.forecast,options:{...base,spanGaps:false,plugins:{legend:{position:'bottom',labels:{filter:i=>!i.text.includes('95%')}}},scales:{x:{ticks:{maxTicksLimit:10}},y:money}}});
new Chart($('c_fc_team'),{type:'bar',data:D.fc_team,options:stack});
</script></body></html>"""


def main():
    t, _ = dd.load_all()
    payload = build_payload(t)
    html = TEMPLATE.replace("__DATA__", json.dumps(payload, default=str).replace("</", "<\\/"))
    html = html.replace("__GEN__", escape(datetime.now().strftime("%Y-%m-%d %H:%M")))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"[dashboard] wrote {OUT}")


if __name__ == "__main__":
    main()

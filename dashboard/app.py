"""Airline Delay & Operational Performance — executive dashboard.

Reads only the precomputed aggregates in dashboard/data/ (built by
`python -m src.dashboard_prep`), so it starts instantly and deploys
without the raw 5.8M-row dataset.

Run:  streamlit run dashboard/app.py
"""

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).parent / "data"
ALL = "All airlines"
BLUE, RED, GREEN, ORANGE = "#4C72B0", "#C44E52", "#55A868", "#DD8452"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DOW = {1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri", 6: "Sat", 7: "Sun"}

st.set_page_config(page_title="Airline Delay Analytics — 2015",
                   page_icon="✈️", layout="wide")


@st.cache_data
def load(files_signature: tuple):
    """Load all aggregates. The signature (file names + modification times)
    is part of the cache key, so editing or adding a data file refreshes it."""
    d = {f.stem: pd.read_csv(f) for f in DATA.glob("*.csv")}
    d["kpis"] = json.loads((DATA / "kpis.json").read_text())
    d["month_hour"] = pd.read_csv(DATA / "month_hour.csv", index_col=0)
    return d


data = load(tuple(sorted((f.name, f.stat().st_mtime) for f in DATA.iterdir())))
kpis = data["kpis"]

# ---------------------------------------------------------------- sidebar --
st.sidebar.title("✈️ Airline Delay Analytics")
st.sidebar.caption("US domestic flights · full year 2015 · "
                   "5.82M flights · US DOT/BTS data")
airline = st.sidebar.selectbox(
    "Airline", [ALL] + sorted(data["airlines"]["AIRLINE_NAME"]))
st.sidebar.markdown(
    "**Definitions**\n\n"
    "- *Delayed* = arrival ≥ 15 min late (DOT standard)\n"
    "- *Controllable delay* = Carrier + Late Aircraft causes\n"
    "- *Cost* @ $74 per delay minute (A4A/FAA direct operating cost)"
)
st.sidebar.markdown(
    "[GitHub repo](https://github.com/NamanSaini04/airline-delay-analytics) · "
    "[Executive summary](https://github.com/NamanSaini04/airline-delay-analytics"
    "/blob/main/reports/executive_summary.md)"
)


def pick(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["AIRLINE_NAME"] == airline]


# ------------------------------------------------------------------- KPIs --
st.title("Airline Delay & Operational Performance — 2015")

if airline == ALL:
    delay_rate, cancel_rate = kpis["delay_rate"], kpis["cancel_rate"]
    n_flights = kpis["flights"]
else:
    row = data["airlines"].set_index("AIRLINE_NAME").loc[airline]
    delay_rate, cancel_rate = row["delay_rate"], row["cancel_rate"]
    n_flights = int(row["flights"])

c = st.columns(5)
c[0].metric("Flights", f"{n_flights / 1e6:.2f}M" if n_flights >= 1e6
            else f"{n_flights:,}")
c[1].metric("Delay rate (15+ min)", f"{delay_rate:.1%}",
            f"{(delay_rate - kpis['delay_rate']) * 100:+.1f} pp vs industry"
            if airline != ALL else None, delta_color="inverse")
c[2].metric("Cancellation rate", f"{cancel_rate:.2%}",
            f"{(cancel_rate - kpis['cancel_rate']) * 100:+.2f} pp vs industry"
            if airline != ALL else None, delta_color="inverse")
c[3].metric("Controllable share of delay",
            f"{kpis['controllable_share']:.0%}" if airline == ALL else "—",
            help="Industry-wide: share of attributed delay minutes from "
                 "Carrier + Late Aircraft causes")
c[4].metric("Direct cost of delay",
            f"${kpis['delay_cost_usd'] / 1e9:.2f}B" if airline == ALL
            else f"${data['airlines'].set_index('AIRLINE_NAME').loc[airline, 'recoverable_cost_m']:,.0f}M",
            help="All airlines: total attributed delay cost. "
                 "Single airline: its controllable (recoverable) cost.")

tab_when, tab_why, tab_who, tab_where, tab_intl = st.tabs(
    ["📅 When", "🧭 Why", "🏆 Airlines", "🗺️ Where", "🌍 vs Emirates"])

# ------------------------------------------------------------------- WHEN --
with tab_when:
    left, right = st.columns(2)

    m = pick(data["monthly"]).sort_values("MONTH")
    m["Month"] = m["MONTH"].map(dict(enumerate(MONTHS, 1)))
    fig = go.Figure()
    fig.add_scatter(x=m["Month"], y=m["delay_rate"] * 100, mode="lines+markers",
                    name="delay rate", line_color=BLUE)
    fig.add_scatter(x=m["Month"], y=m["cancel_rate"] * 100, mode="lines+markers",
                    name="cancellation rate", line_color=RED)
    fig.update_layout(title="Monthly delay & cancellation rate (%)",
                      yaxis_rangemode="tozero", height=380,
                      legend=dict(orientation="h", y=1.12))
    left.plotly_chart(fig, width="stretch")

    h = pick(data["hourly"]).query("5 <= DEP_HOUR <= 23 and flights > 2000")
    fig = px.area(h, x="DEP_HOUR", y=h["delay_rate"] * 100,
                  title="The delay cascade — delay rate by departure hour (%)",
                  labels={"DEP_HOUR": "scheduled departure hour", "y": "% delayed"})
    fig.update_traces(line_color=BLUE)
    fig.update_layout(height=380)
    right.plotly_chart(fig, width="stretch")

    grid = data["month_hour"] * 100
    grid.index = MONTHS
    fig = px.imshow(grid, color_continuous_scale="RdYlGn_r", aspect="auto",
                    title="Fragility map — % delayed by month × departure hour "
                          "(all airlines)",
                    labels={"x": "departure hour", "color": "% delayed"})
    fig.update_layout(height=420)
    st.plotly_chart(fig, width="stretch")

    d = pick(data["dow"]).sort_values("DAY_OF_WEEK")
    d["Day"] = d["DAY_OF_WEEK"].map(DOW)
    fig = px.bar(d, x="Day", y=d["delay_rate"] * 100,
                 title="Delay rate by day of week (%)", labels={"y": "% delayed"})
    fig.update_traces(marker_color=BLUE)
    fig.update_layout(height=330)
    st.plotly_chart(fig, width="stretch")

# -------------------------------------------------------------------- WHY --
with tab_why:
    left, right = st.columns(2)

    causes = data["causes"].set_index("AIRLINE_NAME").loc[airline]
    causes = causes.sort_values(ascending=False)
    colors = [RED if c in ("Carrier", "Late Aircraft") else BLUE
              for c in causes.index]
    fig = go.Figure(go.Bar(x=causes.index, y=causes / causes.sum() * 100,
                           marker_color=colors,
                           text=[f"{v:.1%}" for v in causes / causes.sum()]))
    fig.update_layout(title="Share of delay minutes by DOT cause — "
                            "red = controllable", height=420,
                      yaxis_title="% of attributed delay minutes")
    left.plotly_chart(fig, width="stretch")

    cx = data["cancel_reasons"]
    fig = px.pie(cx, names="reason", values="cancellations", hole=0.45,
                 title="Why flights were cancelled (all airlines)",
                 color_discrete_sequence=[BLUE, RED, ORANGE, GREEN])
    fig.update_layout(height=420)
    right.plotly_chart(fig, width="stretch")

    st.info(
        "**The headline of the whole project:** 72% of delay minutes come from "
        "causes airlines control (Carrier + Late Aircraft). Pure weather is under "
        "5% of delay minutes — but drives 54% of *cancellations*. "
        "Delays are an operations problem; cancellations are a weather problem."
    )

# -------------------------------------------------------------------- WHO --
with tab_who:
    league = data["airlines"].sort_values("delay_rate")
    fig = px.bar(league, y="AIRLINE_NAME", x=league["delay_rate"] * 100,
                 orientation="h", title="Delay rate by airline (%)",
                 labels={"x": "% delayed", "AIRLINE_NAME": ""})
    fig.update_traces(marker_color=[
        GREEN if n == league.iloc[0]["AIRLINE_NAME"]
        else RED if n == league.iloc[-1]["AIRLINE_NAME"] else BLUE
        for n in league["AIRLINE_NAME"]])
    fig.update_layout(height=460)
    st.plotly_chart(fig, width="stretch")

    left, right = st.columns(2)
    fig = px.scatter(
        league, x="controllable_min", y="external_min", size="flights",
        text=league["AIRLINE_NAME"].str.split().str[0], size_max=42,
        title="Fairness quadrant — own-fault vs. exposure delay (min/flight)",
        labels={"controllable_min": "controllable min/flight",
                "external_min": "external min/flight"})
    fig.add_vline(x=league["controllable_min"].mean(), line_dash="dash",
                  line_color="gray")
    fig.add_hline(y=league["external_min"].mean(), line_dash="dash",
                  line_color="gray")
    fig.update_traces(textposition="top center", marker_color=BLUE)
    fig.update_layout(height=460)
    left.plotly_chart(fig, width="stretch")

    cost = league.sort_values("recoverable_cost_m", ascending=False)
    fig = px.bar(cost, y="AIRLINE_NAME", x="recoverable_cost_m", orientation="h",
                 title="Recoverable (controllable-delay) cost, $M/year",
                 labels={"recoverable_cost_m": "$ millions", "AIRLINE_NAME": ""})
    fig.update_traces(marker_color=BLUE)
    fig.update_layout(height=460, yaxis=dict(autorange="reversed"))
    right.plotly_chart(fig, width="stretch")

# ------------------------------------------------------------------ WHERE --
with tab_where:
    ap = data["airports"]
    fig = px.scatter_geo(
        ap, lat="lat", lon="lon", scope="usa", size="departures",
        color="delay_rate", color_continuous_scale="RdYlGn_r",
        range_color=(0.10, 0.30), hover_name="name",
        hover_data={"lat": False, "lon": False,
                    "departures": ":,", "delay_rate": ":.1%"},
        size_max=40, title="Airports — size = departures, color = % delayed "
                           "(all airlines)")
    fig.update_layout(height=520, margin=dict(l=0, r=0, t=40, b=0),
                      coloraxis_colorbar_title="% delayed")
    st.plotly_chart(fig, width="stretch")

    left, right = st.columns(2)
    routes = data["routes"]
    for col, grp, title in ((left, "worst", "🔴 Worst routes (1,000+ flights/yr)"),
                            (right, "best", "🟢 Best routes")):
        t = routes[routes["group"] == grp][["route", "flights", "delay_rate"]]
        t = t.assign(delay_rate=(t["delay_rate"] * 100).round(1))
        col.subheader(title)
        col.dataframe(t.rename(columns={"delay_rate": "% delayed"}),
                      hide_index=True, width="stretch")

# ------------------------------------------------------------ BENCHMARK --
with tab_intl:
    st.warning(
        "**Different data from the other tabs.** Emirates is not in the US DOT "
        "dataset, which covers US airlines on US domestic flights only. This tab uses "
        "**Cirium's On-Time Performance Review 2024**, which measures Emirates and the "
        "top-5 US airlines with one method in one year. Compare airlines within this "
        "tab, not with the 2015 figures elsewhere. The airline filter does not apply here.",
        icon="⚠️",
    )
    bench = data["benchmark_cirium_2024"]
    ek = bench.set_index("airline").loc["Emirates"]
    us = bench[bench["peer_group"] == "US carriers"]

    c = st.columns(4)
    c[0].metric("Emirates on-time arrivals (2024)", f"{ek['otp_arrival']:.1f}%")
    c[1].metric("Gap to Delta", f"{us['otp_arrival'].max() - ek['otp_arrival']:.1f} pp")
    c[2].metric("Gap to US top-5 avg", f"{us['otp_arrival'].mean() - ek['otp_arrival']:.1f} pp")
    c[3].metric("Emirates cancellations", f"{ek['cancel_rate']:.2f}%",
                f"{ek['cancel_rate'] - us['cancel_rate'].mean():+.2f} pp vs US top-5",
                delta_color="inverse")

    group_color = {"US carriers": BLUE, "Gulf carriers": "#8C8C8C"}
    colors = {a: (RED if a == "Emirates" else group_color[g])
              for a, g in zip(bench["airline"], bench["peer_group"])}

    left, right = st.columns(2)
    order = bench.sort_values("otp_arrival")
    fig = go.Figure(go.Bar(
        y=order["airline"], x=order["otp_arrival"], orientation="h",
        marker_color=[colors[a] for a in order["airline"]],
        text=[f"{v:.1f}%" for v in order["otp_arrival"]], textposition="outside"))
    fig.update_layout(title="On-time arrivals, 2024 (%)",
                      xaxis_range=[60, 90], height=440)
    left.plotly_chart(fig, width="stretch")

    fig = go.Figure()
    for _, r in bench.iterrows():
        short = (r["airline"].replace(" Air Lines", "").replace(" Airlines", "")
                 .replace(" Airways", ""))
        fig.add_scatter(x=[r["cancel_rate"]], y=[r["otp_arrival"]],
                        mode="markers+text", text=[short],
                        textposition="top center", showlegend=False,
                        hovertemplate=f"{r['airline']}<br>on time %{{y:.1f}}%"
                                      "<br>cancelled %{x:.2f}%<extra></extra>",
                        marker=dict(size=14, color=colors[r["airline"]]))
    fig.update_layout(title="Reliability trade-off",
                      xaxis_title="cancellation rate, % (left = rarely cancels)",
                      yaxis_title="on-time arrivals, %", height=440,
                      xaxis_range=[0, bench["cancel_rate"].max() * 1.2],
                      yaxis_range=[68, 86])
    right.plotly_chart(fig, width="stretch")
    st.caption("🔴 Emirates · ⚪ other Gulf carriers · 🔵 top-5 US airlines")

    st.info(
        "**Reading it:** Emirates rarely cancels but often runs late. Qatar Airways runs "
        "the same single-hub, long-haul model from Doha and is both punctual and "
        "reliable, so the hub model alone doesn't explain Emirates. The two least "
        "punctual Gulf carriers, Emirates and flydubai, both fly from Dubai "
        "International. That points to Dubai hub congestion, the same pattern seen at "
        "congested US hubs. It's a hypothesis: this data has no airports or delay causes."
    )
    st.caption("Source: Cirium On-Time Performance Review 2024 (full year). On-time = "
               "arrival within 14:59 of schedule. US carriers shown are Cirium's "
               "North America top five, not the whole US industry.")

st.caption(
    "Data: US DOT / Bureau of Transportation Statistics, Reporting Carrier "
    "On-Time Performance, CY2015 · Cost basis: $74/delay-minute (A4A/FAA direct "
    "operating cost) · Full analysis: 6 notebooks in the GitHub repo."
)

# ✈️ Airline Delay & Operational Performance Analytics
### Full Analysis Report — US Domestic Aviation 2015 · International Benchmark 2024

---

## 1. Executive Summary

US domestic aviation ran at **81.4% on-time performance** in 2015 (DOT 15-minute standard). Late flights accumulated **62.7 million attributed delay minutes** — a direct operating cost of roughly **$4.6B** at the A4A/FAA rate of $74 per block minute, before counting a single passenger-time dollar.

The central finding of this analysis: **72% of those delay minutes came from causes within airline control** (own operations + the late-aircraft cascade). Pure weather accounted for under 5% of delay minutes — although weather *did* drive 54% of cancellations. Delay is an operations problem with an operations solution; cancellation is a weather problem needing recovery playbooks. Confusing the two misallocates investment.

The single largest controllable pattern is the **intra-day delay cascade**: delay rates nearly triple from 9% at 6 AM to 26% by evening as lateness compounds through aircraft rotations. Breaking a quarter of that cascade is worth on the order of **$462M per year** industry-wide in direct cost alone.

**International benchmark:** Emirates, which isn't in the US data, arrived on time **74.4%** of the time in 2024 (Cirium). That's **9 points behind Delta** and 5.4 below the average of the top-5 US airlines, measured with one method in one year. It cancels less than any of them (0.49%). The two least punctual Gulf carriers both fly from Dubai, which points at hub congestion, the same pattern this report finds at LaGuardia and O'Hare.

---

## 2. Data & Methodology

| Aspect | Decision |
|---|---|
| Source | Official BTS monthly prezip files (the source behind popular Kaggle mirrors), ingested via a reproducible `curl` loop + `python -m src.data_prep` |
| Scale | 5,819,079 flights; 110 source columns reduced to 24 analyzed |
| "Delayed" | Arrival ≥ 15 minutes late — the DOT standard, making every figure comparable to published statistics |
| Missing values | **Structural only, never imputed**: cancelled/diverted flights have no arrival by definition and are analyzed as their own outcome; delay causes are only attributed for 15+ min delays (DOT rule). Zero unexplained missing values; zero duplicates |
| Controllable delay | Carrier + Late Aircraft causes (the airline's own operation and its compounding); NAS/Weather/Security treated as external |
| Cost basis | $74 per delay minute (A4A/FAA direct aircraft operating cost) — a deliberate **floor** excluding passenger time, misconnections, and loyalty damage |
| International benchmark | Emirates is not in BTS data (US airlines only). §8 uses **Cirium's On-Time Performance Review 2024**, which measures Emirates and the top-5 US airlines with one method in one year. Airline-level only; kept separate from the 2015 analysis |

Data-quality validation (notebook 01) reproduced DOT's published industry figures (≈80% OTP, ≈1.5% cancellations), establishing pipeline trust before any analysis.

![Monthly coverage](figures/01_monthly_coverage.png)

**Known limitations:** cause attribution is carrier-self-reported (the Carrier/NAS boundary can be gamed at the margins); single year of data; no direct weather observations, only DOT weather-delay attribution.

---

## 3. When Does the Network Break? (Temporal Patterns)

### 3.1 Delay is a tail problem

63.5% of flights arrived **early**; the median flight was 5 minutes ahead of schedule. Pain concentrates in the tail: P90 = +34 min, P99 = +167 min, worst flight of the year = 33 hours. Consequently this analysis tracks **delay rate** (share of flights 15+ min late), not mean delay — the mean is dominated by a tail the median passenger never experiences, while the tail drives misconnections, crew-duty breaches, and compensation.

![Delay distribution](figures/02_delay_distribution.png)

### 3.2 Seasonality has two different villains

- **June** is the delay peak — 23.5% of flights late (peak leisure volume meets afternoon convection)
- **February** is the cancellation peak — 4.78% cancelled (Northeast blizzard cycle; airlines pre-cancel to protect the network)
- **Autumn** (12–13% delay rate) is the network's natural ceiling — the June-to-October gap is the seasonal cost of weather + congestion, not an operational defect

![Monthly patterns](figures/02_monthly_delay_cancel.png)

### 3.3 The delay cascade — the most actionable pattern in the dataset

Delay rates climb almost monotonically through the day: **9.0% at 6 AM → 26.3% at the 8 PM peak (2.9×)**. Evening weather is not three times worse than morning weather; this is *accumulated lateness propagating through 5–7 daily legs per aircraft*. The overnight reset proves the mechanism.

![The cascade](figures/02_hourly_cascade.png)

### 3.4 The fragility map

Month × hour, the two axes multiply: a June evening departure carries **up to 37% delay risk vs. 4–6% for an autumn morning** — a 9× spread. The early-morning column stays green in every month of the year.

![Fragility map](figures/02_month_hour_heatmap.png)

**Shock days are a separate category:** on the worst days of 2015 (Jan 4, Mar 1, the late-December storms) 40–50% of the entire national schedule was disrupted. No schedule padding absorbs these; they require pre-cancellation decision support, rebooking automation, and crew-reserve positioning. Day-of-week variation, by contrast, proved minor (16.0%–20.0%) — a factor *not* worth chasing.

---

## 4. Who Causes Delay — and Is It Their Fault? (Causes & Airlines)

### 4.1 Where the minutes come from

Of 62.7M attributed delay minutes: **Late Aircraft 39.8% + Carrier 32.2% = 72% controllable** (red bars), vs. NAS 22.9%, Weather 4.9%, Security 0.1%. Cancellations invert this: Weather 54%, Carrier 28%, NAS 18%.

![Cause breakdown](figures/03_cause_breakdown.png)

### 4.2 The league table — and why it misleads alone

Airline delay rates span **11.3% (Hawaiian) to 29.7% (Spirit)** against an industry mean of 19.5%. But raw rates mix *operation quality* with *network exposure*:

![Airline league](figures/03_airline_league.png)

### 4.3 The fairness quadrant

Decomposing each carrier's delay minutes per flight into **controllable** (own fault) vs. **external** (weather/ATC exposure) changes several verdicts:

- **Delta** runs hub-and-spoke scale at near-best discipline (5.5 controllable min/flight) — the operational benchmark
- **Southwest** has the *lowest external exposure in the industry* (1.8 min/flight, point-to-point network) yet 8.0 controllable min/flight — its lateness is largely its own turnaround speed
- **Frontier (10.8) and Spirit (10.0)** controllable min/flight — the ultra-low-cost model of tight turnarounds and no spare aircraft, visible in the data
- **Virgin America / US Airways** — below-average own-fault delay on above-average exposure: forgivable lateness

![Fairness quadrant](figures/03_controllable_scatter.png)

---

## 5. Where Does Delay Live? (Airports & Routes)

- **Worst majors:** LaGuardia 23.4%, O'Hare 23.1%, Miami 22.4% — congested connecting hubs where runway demand, banked schedules, and weather stack
- **Cleanest majors:** Salt Lake City 13.1%, Portland 13.2%
- **Scale is innocent:** Atlanta, the biggest airport in the dataset (379K departures), runs *better than the national average* (15.8%). Congestion-relative-to-capacity is the killer, not volume
- **Worst routes** are short hops between congested fields — DCA→JFK 35.2%, ORD→COS 33.9%, LGA→CMH 33.3% (all 3+ daily). Chronic route lateness at this level usually means the published block time is fiction
- **Distance effect:** delay *rates* are nearly flat by distance, but **in-air recovery grows with length** (−2.2 min under 250 mi vs. −8.9 min over 2,000 mi). Short-haul flying *transmits* delay; long-haul *dampens* it — the physical mechanism behind the cascade

![Airport league](figures/04_airport_league.png)
![Distance effect](figures/04_distance_effect.png)

An interactive delay map (all airports, sized by traffic, colored by punctuality) is available as [`figures/04_airport_map.html`](figures/04_airport_map.html) and in the [Streamlit dashboard](../dashboard/app.py).

---

## 6. What Is It Worth? (KPIs & Scenarios)

![KPI scorecard](figures/05_kpi_dashboard.png)

**Recoverable (controllable-delay) cost by airline** puts Southwest (~$751M/yr) and American (~$413M/yr) at the top by absolute dollars — scale determines where the money is; the quadrant (§4.3) determines how hard it is to get.

Conservative scenario envelopes, direct cost only:

| Scenario | Lever | Savings |
|---|---|---|
| A. Break 25% of the late-aircraft cascade | first-bank protection, mid-day recovery buffers | **≈ $462M/yr** (6.2M min) |
| B. Cut carrier-caused delay 10% | turnaround process, overnight maintenance readiness | **≈ $149M/yr** (2.0M min) |
| C. ULCC turnaround catch-up | Frontier/Spirit close half their gap to industry-mean discipline | computed in notebook 05 |

![Recoverable cost](figures/05_recoverable_cost.png)

---

## 7. Can Delay Be Predicted? (Modeling)

A gradient-boosted model was trained to predict *at booking time* whether a flight arrives 15+ minutes late — with strict leakage rules (`DEPARTURE_DELAY` banned; cancelled flights excluded) and a **temporal split** (train Jan–Sep, test Oct–Dec) simulating genuine deployment.

**Honest results:**

- **AUC 0.611** on the future quarter, vs. **0.602** for a no-ML rate-table baseline — the smart simple alternative delivers ~90% of the value
- **Top-10% risk targeting captures 16% of delays (1.6× lift)** — a fixed intervention budget (spare aircraft, proactive rebooking) goes ~60% further than random attention
- A 2.5× larger model landed on the **same AUC to three decimals**: this is an *information* ceiling, not a capacity one. Booking-time schedule features capture structural risk only; the day-of variance lives in weather and ATC events unknowable months ahead
- Permutation importance confirms the model rediscovered the project: departure hour (the cascade) and origin airport (congestion) dominate

![Lift curve](figures/06_lift_curve.png)
![Feature importance](figures/06_feature_importance.png)

The measured ceiling **quantifies the business case for adding weather-forecast data** — the clearly identified next feature for a short-horizon version. Model artifact: [`models/delay_risk_hgb.joblib`](../models).

---

## 8. International Benchmark — Emirates

Emirates is absent from the BTS data, which covers US airlines on US domestic flights only, and no public flight-level Emirates dataset exists. This section therefore uses **Cirium's On-Time Performance Review 2024**: full-year 2024, network-wide, with on-time defined as arrival within 14:59 of schedule (equivalent to the DOT rule). Because Cirium measures Emirates and the US airlines **with the same method in the same year**, comparisons *within* this section are like-for-like. They must not be read against the 2015 figures elsewhere in this report.

- **Emirates: 74.42% on-time arrivals** in 2024, ranked 9th of 10 in Cirium's Middle East & Africa table (172,171 flights)
- **9.0 points behind Delta** (83.46%) and **5.4 points below the average of the top-5 US airlines** (79.84%). Note that this compares with Cirium's North American top five, not the whole US industry
- **8.4 points behind its closest hub rival, Qatar Airways** (82.83%). Only flydubai, which shares Emirates' Dubai hub, did worse in the Gulf (70.44%)

![Emirates benchmark](figures/07_emirates_benchmark.png)

**The reliability trade-off.** Emirates cancels only **0.49%** of flights, less than every top-5 US airline (average 1.22%). It completes its schedule but runs late. A hub-and-spoke explanation (hold late long-haul flights for connecting passengers rather than cancel) is tempting, but **Qatar Airways rules it out as the whole story**: it runs the same single-hub long-haul model from Doha, cancels even less (0.28%), and is 8 points more punctual. The sharper signal is the airport. The two least punctual Gulf carriers, Emirates and flydubai, both fly from **Dubai International**. That mirrors §5, where congested hubs (LaGuardia, O'Hare) made their airlines late. With airline-level data this remains a hypothesis that flight-level Emirates data would be needed to test.

![OTP vs cancellations](figures/07_otp_vs_cancellations.png)

---

## 9. Recommendations

| # | Action | Evidence | Order-of-magnitude value |
|---|---|---|---|
| 1 | **Protect the first morning bank** — overnight maintenance readiness, strict first-departure discipline | cascade 9% → 26% intraday; late aircraft = 39.8% of minutes | part of Scenario A |
| 2 | **Mid-day recovery buffers; de-bank peaks at congested hubs** | cascade + hub league table | ≈ $462M/yr industry-wide (Scenario A) |
| 3 | **Turnaround investment at controllable-heavy carriers** (UA, ULCCs → Delta's 5.5 min/flight benchmark) | fairness quadrant | ≈ $149M+/yr (Scenarios B/C) |
| 4 | **Republish honest block times on chronically late routes** | worst routes 33–35% delayed at 3+ daily frequency | connection integrity, OTP optics |
| 5 | **Winter playbooks:** pre-cancel decision support, rebooking automation | Feb 4.78% cancels; 54% weather; shock days ~50% disrupted | passenger-cost avoidance |
| 6 | **Pad schedules by month × hour cell, not flat averages** | fragility map 4%→37% spread | schedule efficiency |
| 7 | **Deploy the risk model for intervention triage; fund the weather join** | 1.6× lift today; ceiling quantified | intervention budget efficiency |

---

## 10. Future Work

- NOAA / forecast weather join (quantified next AUC source — §7)
- Flight-level Emirates data (commercial API, e.g. FlightAware or Cirium) to test the Dubai-hub congestion hypothesis from §8
- Multi-year analysis (2015–2019) to separate seasonal vs. structural trends
- Regression on delay *minutes* for compensation-cost use cases
- Live deployment of the [Streamlit dashboard](../dashboard/app.py)

## Appendix — Reproducibility

Every number in this report traces to an executed notebook (`notebooks/01`–`07`), every notebook to its source: the raw government files for 01–06, and the transcribed Cirium 2024 tables in `data/external/` (with page references) for 07. Full pipeline: download 12 BTS zips (README) → `python -m src.data_prep` → run notebooks in order → `python -m src.dashboard_prep` for the dashboard. Definitions and constants are centralized in `src/config.py`.

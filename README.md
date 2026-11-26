# ✈️ Airline Delay & Operational Performance Analytics

End-to-end data analytics project analyzing **5.8M+ US domestic flights (2015)** to identify
the major drivers of flight delays and cancellations, and to recommend operational
improvements that airlines can act on.

> **Status:** ✅ Complete — 7 notebooks (incl. delay-risk model and Emirates benchmark), Streamlit dashboard, 21 figures.
> 🚀 **[Live dashboard](https://airline-delay-dashboard-2015.streamlit.app/)** · 📊 **[Full analysis report](reports/full_report.md)** ([PDF](reports/full_report.pdf)) · 📝 [Executive summary](reports/executive_summary.md)

---

## 🎯 Business Problem

Flight delays cost the US aviation industry an estimated **$30B+ per year** in crew overtime,
fuel burn, passenger compensation, and lost loyalty. Airlines need to know:

- Which airlines and airports underperform on punctuality — and *why*?
- How much delay is within the airline's control (crew, maintenance, turnaround) vs.
  external (weather, air traffic control)?
- When (month, day, hour) is the network most fragile?
- Where should operational investment go to maximize on-time performance (OTP)?

## 📊 Dataset

**US DOT / BTS "Reporting Carrier On-Time Performance" (2015)** — downloaded directly
from the [Bureau of Transportation Statistics](https://transtats.bts.gov/) monthly
prezip files (the official source behind the popular Kaggle flight-delays datasets).

| File | Rows | Description |
|---|---|---|
| `ontime_2015_{1..12}.zip` | ~5.8M total | One row per scheduled flight: schedule, actual times, delays, cancellations, delay-cause breakdown (110 columns; we ingest 24) |
| `airports_lookup.csv` | ~320 | IATA airport code → city, state (derived from the flight files during ingestion) |

Carrier names for the 14 DOT reporting airlines of 2015 are pinned in `src/config.py`.
Delay causes follow the official DOT taxonomy: **Carrier, Weather, NAS (air system),
Security, Late Aircraft**.

**International benchmark (Emirates):** the BTS data covers US airlines only, so Emirates
is compared using **Cirium's On-Time Performance Review 2024**, which measures Emirates and
the top-5 US airlines with one method in one year. The figures are transcribed with page
references in [`data/external/`](data/external/). They are airline-level only and are kept
separate from the 2015 analysis.

## 🛠️ Tech Stack

Python · Pandas · NumPy · Matplotlib · Seaborn · Plotly · Jupyter

## 📁 Project Structure

```
airline-delay-analytics/
├── data/
│   ├── raw/            # BTS monthly zips (not committed; see How to Run)
│   ├── processed/      # cleaned analysis-ready parquet (not committed)
│   └── external/       # Cirium 2024 benchmark incl. Emirates (committed, sourced)
├── notebooks/
│   ├── 01_data_cleaning.ipynb
│   ├── 02_eda_delay_patterns.ipynb
│   ├── 03_delay_causes_and_airlines.ipynb
│   ├── 04_airports_and_routes.ipynb
│   ├── 05_kpis_and_recommendations.ipynb
│   ├── 06_delay_prediction.ipynb
│   └── 07_international_benchmark_emirates.ipynb
├── src/                # reusable helper modules
│   ├── config.py       # paths, constants, plot style
│   ├── data_prep.py    # loading + cleaning pipeline
│   ├── dashboard_prep.py  # builds the small aggregates the dashboard reads
│   └── report_pdf.py   # renders reports/full_report.md to PDF
├── reports/            # full report (md + PDF), executive summary, figures/
├── models/             # trained delay-risk model (joblib)
├── dashboard/          # Streamlit app (live on Streamlit Community Cloud)
├── requirements.txt
└── README.md
```

## 🔑 Key KPIs

- **On-Time Performance (OTP %)** — flights arriving < 15 min late (DOT standard)
- **Average / median arrival delay** (minutes)
- **Cancellation rate (%)** and diversion rate
- **Controllable delay share** — % of delay minutes from Carrier + Late Aircraft causes
- **Delay cost proxy** — total delay minutes × industry cost-per-minute estimate

## 💡 Key Findings

- **81.4% on-time performance** across 5.82M flights; delay is a *tail* problem — 63.5% of flights arrive early, but the P99 flight is +167 minutes late
- **72% of the 62.7M attributed delay minutes are airline-controllable** (Carrier 32.2% + Late Aircraft 39.8%); pure weather is only 4.9% — yet weather drives **54% of cancellations**
- **The delay cascade:** delay rates nearly triple from 9% at 6 AM to 26% by evening as lateness compounds through aircraft rotations — the single biggest controllable pattern
- **June is worst for delays (23.5%), February for cancellations (4.78%)**; the month × hour "fragility map" shows a 4%→37% risk spread between the safest and riskiest cells
- **Emirates benchmark (Cirium 2024):** Emirates arrived on time **74.4%** of the time, **9.0 pp behind Delta** and 5.4 pp below the top-5 US average. It cancels less than any of them (0.49%). Qatar Airways runs the same hub model and is 8 pp more punctual, while the two least punctual Gulf carriers both fly from Dubai, which points at hub congestion rather than the operating model
- **Airline delay rates span 11.3% (Hawaiian) to 29.7% (Spirit)**, but decomposing controllable vs. external delay changes the verdicts — Southwest has the lowest weather/ATC exposure in the industry and above-average self-inflicted delay
- **Geography = exposure:** LGA/ORD/MIA run 22–23% delayed vs. SLC/PDX at ~13%; Atlanta (biggest airport, 15.8%) proves scale is innocent — congestion-to-capacity is the killer
- Direct operating cost of delay ≈ **$4.6B/year** (at $74/block-minute, a conservative floor); breaking 25% of the late-aircraft cascade alone is worth ≈ **$462M/year** industry-wide

## 📈 Interactive Dashboard

**Live demo: https://airline-delay-dashboard-2015.streamlit.app/** (Streamlit Community Cloud)

A Streamlit executive dashboard with an airline filter, KPI scorecard, and four
views (When / Why / Airlines / Where — including the interactive US delay map).
It reads only the precomputed aggregates in `dashboard/data/` (~51 KB, committed),
so it runs instantly **without downloading the raw data**:

```bash
pip install -r requirements.txt
streamlit run dashboard/app.py
```

To rebuild the aggregates from raw data: `python -m src.dashboard_prep`

## 🚀 How to Run

```bash
pip install -r requirements.txt

# Download the 12 monthly BTS files (~260 MB) into data/raw/
for m in $(seq 1 12); do
  curl -L -o data/raw/ontime_2015_$m.zip \
    "https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2015_$m.zip"
done

python -m src.data_prep   # one-time ingestion -> data/processed/flights_2015.parquet
jupyter notebook notebooks/
```

## 🔮 Future Improvements

- Join NOAA/forecast weather data — notebook 06 *quantifies* this need: booking-time
  features cap out at AUC ≈ 0.61, and weather is where the next chunk of signal lives
- Multi-year analysis (2015–2019) to separate seasonal vs. structural patterns
- Regression on delay minutes (compensation-cost use cases) vs. the DOT 15-min cut
- Power BI / Streamlit executive dashboard

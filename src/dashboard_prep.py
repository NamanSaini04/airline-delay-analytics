"""Precompute compact aggregates for the Streamlit dashboard.

The dashboard never touches the 5.8M-row parquet: this script reduces it to
a few small CSVs (< 1 MB total) in dashboard/data/, so the app loads
instantly and can be deployed without shipping raw data.

Run from the project root:
    python -m src.dashboard_prep
"""

import json

import pandas as pd

from src.config import (CANCELLATION_REASONS, CONTROLLABLE_CAUSES,
                        COST_PER_DELAY_MINUTE_USD, DELAY_CAUSE_COLS,
                        PROJECT_ROOT, RAW_DIR)
from src.data_prep import load_processed

OUT_DIR = PROJECT_ROOT / "dashboard" / "data"
ALL = "All airlines"


def _with_all(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Aggregate per airline plus an 'All airlines' rollup."""
    per = df.groupby(["AIRLINE_NAME", *by], observed=True)
    both = [
        per.agg(
            flights=("CANCELLED", "size"),
            delay_rate=("IS_DELAYED", "mean"),
            cancel_rate=("CANCELLED", "mean"),
        ).reset_index(),
        df.groupby(by, observed=True)
        .agg(
            flights=("CANCELLED", "size"),
            delay_rate=("IS_DELAYED", "mean"),
            cancel_rate=("CANCELLED", "mean"),
        )
        .reset_index()
        .assign(AIRLINE_NAME=ALL),
    ]
    return pd.concat(both, ignore_index=True)


def write_benchmark() -> None:
    """Copy the external Cirium 2024 benchmark (incl. Emirates) for the app.

    Separate from main() so it can run without the raw BTS data.
    """
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bench = pd.read_csv(PROJECT_ROOT / "data" / "external" / "cirium_otp_2024.csv")
    bench["cancel_rate"] = (100 - bench["completion_factor"]).round(2)
    bench["total_flights"] = bench["total_flights"].astype("Int64")
    bench.to_csv(OUT_DIR / "benchmark_cirium_2024.csv", index=False)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_benchmark()
    flights = load_processed()
    flights["IS_DELAYED"] = flights["IS_DELAYED"].astype(float)
    cause_cols = list(DELAY_CAUSE_COLS)

    # ---- headline KPIs -------------------------------------------------
    total_attr = float(flights[cause_cols].sum().sum())
    controllable = float(flights[CONTROLLABLE_CAUSES].sum().sum())
    arrived = flights.dropna(subset=["ARRIVAL_DELAY"])
    kpis = {
        "flights": int(len(flights)),
        "otp": float((arrived["ARRIVAL_DELAY"] < 15).mean()),
        "delayed": int(flights["IS_DELAYED"].sum()),
        "delay_rate": float(flights["IS_DELAYED"].mean()),
        "cancel_rate": float(flights["CANCELLED"].mean()),
        "attributed_minutes": total_attr,
        "controllable_share": controllable / total_attr,
        "delay_cost_usd": total_attr * COST_PER_DELAY_MINUTE_USD,
        "controllable_cost_usd": controllable * COST_PER_DELAY_MINUTE_USD,
    }
    (OUT_DIR / "kpis.json").write_text(json.dumps(kpis, indent=2))

    # ---- temporal patterns (per airline + All) -------------------------
    _with_all(flights, ["MONTH"]).to_csv(OUT_DIR / "monthly.csv", index=False)
    _with_all(flights, ["DAY_OF_WEEK"]).to_csv(OUT_DIR / "dow.csv", index=False)
    _with_all(
        flights.dropna(subset=["ARRIVAL_DELAY"]), ["DEP_HOUR"]
    ).to_csv(OUT_DIR / "hourly.csv", index=False)

    grid = arrived.pivot_table(
        index="MONTH", columns="DEP_HOUR", values="IS_DELAYED",
        aggfunc="mean", observed=True,
    ).loc[:, 5:23]
    grid.to_csv(OUT_DIR / "month_hour.csv")

    # ---- delay causes (per airline + All) ------------------------------
    per_airline = flights.groupby("AIRLINE_NAME", observed=True)[cause_cols].sum()
    causes = pd.concat(
        [per_airline, flights[cause_cols].sum().to_frame(ALL).T]
    ).rename(columns=DELAY_CAUSE_COLS)
    causes.index.name = "AIRLINE_NAME"
    causes.to_csv(OUT_DIR / "causes.csv")

    cancel_mix = (
        flights.loc[flights["CANCELLED"] == 1, "CANCELLATION_REASON"]
        .map(CANCELLATION_REASONS).value_counts().rename_axis("reason")
    )
    cancel_mix.to_frame("cancellations").to_csv(OUT_DIR / "cancel_reasons.csv")

    # ---- airline league ------------------------------------------------
    league = flights.groupby("AIRLINE_NAME", observed=True).agg(
        flights=("AIRLINE_NAME", "size"),
        delay_rate=("IS_DELAYED", "mean"),
        cancel_rate=("CANCELLED", "mean"),
        avg_delay_min=("DELAY_MINUTES", "mean"),
    )
    per_flight = per_airline.div(league["flights"], axis=0)
    league["controllable_min"] = per_flight[CONTROLLABLE_CAUSES].sum(axis=1)
    league["external_min"] = per_flight.drop(columns=CONTROLLABLE_CAUSES).sum(axis=1)
    league["recoverable_cost_m"] = (
        per_airline[CONTROLLABLE_CAUSES].sum(axis=1)
        * COST_PER_DELAY_MINUTE_USD / 1e6
    )
    league.to_csv(OUT_DIR / "airlines.csv")

    # ---- geography -----------------------------------------------------
    coords = pd.read_csv(
        RAW_DIR / "openflights_airports.dat", header=None,
        names=["id", "name", "city", "country", "IATA", "ICAO", "lat", "lon",
               "alt", "tz", "dst", "tzdb", "type", "source"],
    )[["IATA", "name", "lat", "lon"]]

    by_airport = (
        flights.groupby("ORIGIN_AIRPORT", observed=True)
        .agg(departures=("ORIGIN_AIRPORT", "size"),
             delay_rate=("IS_DELAYED", "mean"),
             avg_dep_delay=("DEPARTURE_DELAY", "mean"))
        .query("departures >= 10_000")
        .reset_index(names="IATA")
        .merge(coords, on="IATA", how="left")
        .dropna(subset=["lat"])
    )
    by_airport.to_csv(OUT_DIR / "airports.csv", index=False)

    routes = (
        flights.groupby(["ORIGIN_AIRPORT", "DESTINATION_AIRPORT"], observed=True)
        .agg(flights=("IS_DELAYED", "size"), delay_rate=("IS_DELAYED", "mean"))
        .query("flights >= 1000")
        .reset_index()
    )
    routes["route"] = routes["ORIGIN_AIRPORT"].astype(str) + " → " + \
        routes["DESTINATION_AIRPORT"].astype(str)
    pd.concat([
        routes.nlargest(15, "delay_rate").assign(group="worst"),
        routes.nsmallest(15, "delay_rate").assign(group="best"),
    ])[["route", "flights", "delay_rate", "group"]].to_csv(
        OUT_DIR / "routes.csv", index=False
    )

    total_kb = sum(f.stat().st_size for f in OUT_DIR.iterdir()) / 1024
    print(f"wrote {len(list(OUT_DIR.iterdir()))} files to {OUT_DIR} ({total_kb:,.0f} KB)")


if __name__ == "__main__":
    main()

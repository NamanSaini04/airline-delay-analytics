"""Data ingestion and cleaning pipeline for the 2015 US BTS on-time dataset.

Source: Bureau of Transportation Statistics (BTS) "Reporting Carrier On-Time
Performance" monthly prezip files — the official source behind every
"flight delays" dataset you see on Kaggle.

Design: ingestion (12 monthly zips -> one parquet) is separated from
cleaning (parquet -> analysis-ready table), and each cleaning step is a
small named function so the notebook reads like a story.

Run the one-time ingestion from the project root with:
    python -m src.data_prep
"""

import zipfile

import pandas as pd

from src.config import CARRIER_NAMES, OTP_THRESHOLD_MIN, PROCESSED_DIR, RAW_DIR

# BTS ships 110 columns; we load the 22 we analyze and rename them to
# consistent snake-free analysis names. This cuts memory ~5x.
BTS_RENAME = {
    "Year": "YEAR",
    "Month": "MONTH",
    "DayofMonth": "DAY",
    "DayOfWeek": "DAY_OF_WEEK",
    "FlightDate": "FLIGHT_DATE",
    "Reporting_Airline": "AIRLINE",
    "Flight_Number_Reporting_Airline": "FLIGHT_NUMBER",
    "Tail_Number": "TAIL_NUMBER",
    "Origin": "ORIGIN_AIRPORT",
    "OriginCityName": "ORIGIN_CITY",
    "OriginState": "ORIGIN_STATE",
    "Dest": "DESTINATION_AIRPORT",
    "CRSDepTime": "SCHEDULED_DEPARTURE",
    "DepDelay": "DEPARTURE_DELAY",
    "CRSElapsedTime": "SCHEDULED_TIME",
    "ActualElapsedTime": "ELAPSED_TIME",
    "Distance": "DISTANCE",
    "ArrDelay": "ARRIVAL_DELAY",
    "Cancelled": "CANCELLED",
    "CancellationCode": "CANCELLATION_REASON",
    "Diverted": "DIVERTED",
    "CarrierDelay": "AIRLINE_DELAY",
    "WeatherDelay": "WEATHER_DELAY",
    "NASDelay": "AIR_SYSTEM_DELAY",
    "SecurityDelay": "SECURITY_DELAY",
    "LateAircraftDelay": "LATE_AIRCRAFT_DELAY",
}

DTYPES = {
    "Reporting_Airline": "category",
    "Origin": "category",
    "OriginCityName": "category",
    "OriginState": "category",
    "Dest": "category",
    # Mostly-empty column: reading as category breaks on all-NaN chunks,
    # so read as string and convert after concatenation.
    "CancellationCode": "str",
    "Month": "int8",
    "DayofMonth": "int8",
    "DayOfWeek": "int8",
}

RAW_PARQUET = "flights_2015"


def _read_month_zip(month: int) -> pd.DataFrame:
    """Read one BTS monthly zip (which contains the CSV plus a readme)."""
    zip_path = RAW_DIR / f"ontime_2015_{month}.zip"
    csv_name = (
        "On_Time_Reporting_Carrier_On_Time_Performance"
        f"_(1987_present)_2015_{month}.csv"
    )
    with zipfile.ZipFile(zip_path) as zf, zf.open(csv_name) as f:
        return pd.read_csv(
            f, usecols=list(BTS_RENAME), dtype=DTYPES, parse_dates=["FlightDate"]
        )


def build_raw_parquet() -> pd.DataFrame:
    """One-time ingestion: 12 monthly zips -> single parquet in data/processed.

    Parquet preserves dtypes and reloads in seconds; re-parsing 12 CSVs
    takes minutes. Every notebook starts from this file.
    """
    months = []
    for m in range(1, 13):
        df = _read_month_zip(m)
        print(f"  month {m:>2}: {len(df):,} flights")
        months.append(df)
    flights = pd.concat(months, ignore_index=True).rename(columns=BTS_RENAME)
    # BTS encodes these flags as 0.00/1.00 floats.
    flights["CANCELLED"] = flights["CANCELLED"].astype("int8")
    flights["DIVERTED"] = flights["DIVERTED"].astype("int8")
    flights["CANCELLATION_REASON"] = flights["CANCELLATION_REASON"].astype("category")
    # Derive the airport lookup from the data itself (BTS's separate lookup
    # download is unreliable), then drop the bulky city columns.
    airports = (
        flights[["ORIGIN_AIRPORT", "ORIGIN_CITY", "ORIGIN_STATE"]]
        .drop_duplicates("ORIGIN_AIRPORT")
        .rename(columns={
            "ORIGIN_AIRPORT": "AIRPORT",
            "ORIGIN_CITY": "CITY",
            "ORIGIN_STATE": "STATE",
        })
        .sort_values("AIRPORT")
    )
    airports.to_csv(RAW_DIR / "airports_lookup.csv", index=False)
    flights = flights.drop(columns=["ORIGIN_CITY", "ORIGIN_STATE"])
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    flights.to_parquet(PROCESSED_DIR / f"{RAW_PARQUET}.parquet", index=False)
    return flights


def load_raw() -> pd.DataFrame:
    """Load the ingested (but not yet cleaned) full-year table."""
    return pd.read_parquet(PROCESSED_DIR / f"{RAW_PARQUET}.parquet")


def load_lookups() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Lookup tables: carrier code -> name, airport code -> city/state."""
    airlines = pd.DataFrame(
        CARRIER_NAMES.items(), columns=["AIRLINE", "AIRLINE_NAME"]
    )
    airports = pd.read_csv(RAW_DIR / "airports_lookup.csv")
    return airlines, airports


# ------------------------------------------------------------- cleaning ---
def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add hour-of-day and season features for temporal analysis."""
    df = df.copy()
    # SCHEDULED_DEPARTURE is HHMM as an integer (e.g. 1430 = 2:30 PM).
    df["DEP_HOUR"] = (df["SCHEDULED_DEPARTURE"] // 100).clip(0, 23).astype("int8")
    df["SEASON"] = df["MONTH"].map(
        {12: "Winter", 1: "Winter", 2: "Winter",
         3: "Spring", 4: "Spring", 5: "Spring",
         6: "Summer", 7: "Summer", 8: "Summer",
         9: "Fall", 10: "Fall", 11: "Fall"}
    ).astype("category")
    return df


def add_performance_flags(df: pd.DataFrame) -> pd.DataFrame:
    """Add the DOT on-time flag and a total-delay-minutes helper column.

    IS_DELAYED is left as NaN-safe: cancelled/diverted flights have no
    arrival delay and are analyzed as their own outcome, never imputed.
    """
    df = df.copy()
    # Nullable Int8: 1/0 for flights that arrived, <NA> for cancelled/diverted.
    df["IS_DELAYED"] = (df["ARRIVAL_DELAY"] >= OTP_THRESHOLD_MIN).astype("Int8")
    df.loc[df["ARRIVAL_DELAY"].isna(), "IS_DELAYED"] = pd.NA
    df["DELAY_MINUTES"] = df["ARRIVAL_DELAY"].clip(lower=0)
    return df


def add_airline_names(df: pd.DataFrame) -> pd.DataFrame:
    """Merge readable carrier names ('WN' -> 'Southwest Airlines Co.')."""
    airlines, _ = load_lookups()
    return df.merge(airlines, on="AIRLINE", how="left")


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Full cleaning pipeline. Returns an analysis-ready DataFrame."""
    return (
        df.pipe(add_time_features)
        .pipe(add_performance_flags)
        .pipe(add_airline_names)
        .drop_duplicates()
    )


def save_processed(df: pd.DataFrame, name: str = "flights_clean") -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_parquet(PROCESSED_DIR / f"{name}.parquet", index=False)


def load_processed(name: str = "flights_clean") -> pd.DataFrame:
    return pd.read_parquet(PROCESSED_DIR / f"{name}.parquet")


if __name__ == "__main__":
    print("Ingesting 12 monthly BTS files...")
    flights = build_raw_parquet()
    print(f"Done: {len(flights):,} flights -> data/processed/{RAW_PARQUET}.parquet")

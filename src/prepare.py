
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd


RAW_PATH = Path("data/raw/archive.csv")
OUT_DATA = Path("data/observations.csv")
OUT_INVENTORY = Path("data/inventory.json")

EXPECTED_SHA256 = "10ca6ad5bbd137ff745cb1b86e8885bed1f57c574f6e7df82ac8f4ef87dd9135"


def verify_checksum(path):
    file_hash = hashlib.sha256(path.read_bytes()).hexdigest()

    if file_hash != EXPECTED_SHA256:
        raise ValueError("The dataset checksum is incorrect!")

    return file_hash


def clean_observations(df):

    columns = [
        "Year",
        "Month",
        "Carbon Dioxide (ppm)"
    ]

    # Check that all required columns exist
    for column in columns:
        if column not in df.columns:
            raise ValueError(f"Missing column: {column}")

    cleaned = df[columns].copy()

    cleaned.columns = ["year", "month", "co2_ppm"]

    # Check for missing dates
    if cleaned[["year", "month"]].isna().any().any():
        raise ValueError("Year or month is missing!")

    # Convert dates to numeric values
    cleaned["year"] = pd.to_numeric(cleaned["year"], errors="raise")
    cleaned["month"] = pd.to_numeric(cleaned["month"], errors="raise")

    # Check that dates contain finite whole numbers
    dates = cleaned[["year", "month"]].to_numpy(dtype=float)

    if not np.isfinite(dates).all():
        raise ValueError("Year and month must be finite!")

    if ((cleaned["year"] % 1) != 0).any():
        raise ValueError("Year must be an integer!")

    if ((cleaned["month"] % 1) != 0).any():
        raise ValueError("Month must be an integer!")

    # Convert year and month to integers
    cleaned["year"] = cleaned["year"].astype(int)
    cleaned["month"] = cleaned["month"].astype(int)

    # Check valid months
    if not cleaned["month"].between(1, 12).all():
        raise ValueError("Invalid month!")

    # Check duplicate dates
    if cleaned.duplicated(["year", "month"]).any():
        raise ValueError("Duplicate year and month!")

    # Convert CO2 values to numbers
    cleaned["co2_ppm"] = pd.to_numeric(
        cleaned["co2_ppm"], errors="raise"
    )

    # Remove missing CO2 measurements
    cleaned = cleaned.dropna(subset=["co2_ppm"]).copy()

    # Check that at least one observation remains
    if cleaned.empty:
        raise ValueError("No valid CO2 observations found!")

    # Check that CO2 values are finite and positive
    values = cleaned["co2_ppm"].to_numpy(dtype=float)

    if not np.isfinite(values).all():
        raise ValueError("CO2 values must be finite!")

    if (values <= 0).any():
        raise ValueError("CO2 values must be positive!")

    # Sort observations by date
    cleaned = cleaned.sort_values(
        ["year", "month"]
    ).reset_index(drop=True)

    return cleaned


def main():

    # Verify the original dataset
    source_hash = verify_checksum(RAW_PATH)

    # Read and clean the dataset
    raw = pd.read_csv(RAW_PATH)
    cleaned = clean_observations(raw)

    # Create output directory
    OUT_DATA.parent.mkdir(parents=True, exist_ok=True)

    # Save cleaned observations
    cleaned.to_csv(OUT_DATA, index=False)

    # Find months with missing CO2 measurements
    missing = raw.loc[
        raw["Carbon Dioxide (ppm)"].isna(),
        ["Year", "Month"]
    ]

    missing_months = [
        f"{int(row.Year):04d}-{int(row.Month):02d}"
        for row in missing.itertuples(index=False)
    ]

    # Get the first and last actual measurements
    first = cleaned.iloc[0]
    last = cleaned.iloc[-1]

    # Create dataset inventory
    inventory = {
        "source_sha256": source_hash,
        "raw_rows": int(len(raw)),
        "observed_rows": int(len(cleaned)),
        "missing_rows": int(len(raw) - len(cleaned)),
        "first_month": f"{int(first['year']):04d}-{int(first['month']):02d}",
        "last_month": f"{int(last['year']):04d}-{int(last['month']):02d}",
        "missing_months": missing_months
    }

    # Save inventory
    OUT_INVENTORY.write_text(
        json.dumps(inventory, indent=2),
        encoding="utf-8"
    )

    print("Data preparation completed!")
    print("Original rows:", len(raw))
    print("Cleaned rows:", len(cleaned))
    print("Missing rows:", len(raw) - len(cleaned))


if __name__ == "__main__":
    main()

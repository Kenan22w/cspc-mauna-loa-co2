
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

    for column in columns:
        if column not in df.columns:
            raise ValueError(f"Missing column: {column}")

    cleaned = df[columns].copy()

    cleaned.columns = ["year", "month", "co2_ppm"]

    # Check that year and month are available
    if cleaned[["year", "month"]].isna().any().any():
        raise ValueError("Year or month is missing!")

    # Check that months are between 1 and 12
    if not cleaned["month"].between(1, 12).all():
        raise ValueError("Invalid month!")

    # Check for duplicate dates
    if cleaned.duplicated(["year", "month"]).any():
        raise ValueError("Duplicate year and month!")

    # Remove rows without CO2 measurements
    cleaned = cleaned.dropna(subset=["co2_ppm"]).copy()

    # Check CO2 values
    cleaned["co2_ppm"] = pd.to_numeric(
        cleaned["co2_ppm"], errors="raise"
    )

    values = cleaned["co2_ppm"].to_numpy(dtype=float)

    if not np.isfinite(values).all():
        raise ValueError("CO2 values must be finite!")

    if (values <= 0).any():
        raise ValueError("CO2 values must be positive!")

    # Sort the observations by date
    cleaned = cleaned.sort_values(
        ["year", "month"]
    ).reset_index(drop=True)

    return cleaned


def main():

    # Check the original dataset
    source_hash = verify_checksum(RAW_PATH)

    # Read and clean the data
    raw = pd.read_csv(RAW_PATH)
    cleaned = clean_observations(raw)

    # Create the output folder if needed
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

    # Find the first and last months
    dates = raw[["Year", "Month"]].dropna().sort_values(
        ["Year", "Month"]
    )

    first = dates.iloc[0]
    last = dates.iloc[-1]

    # Store information about the dataset
    inventory = {
        "source_sha256": source_hash,
        "raw_rows": int(len(raw)),
        "observed_rows": int(len(cleaned)),
        "missing_rows": int(len(raw) - len(cleaned)),
        "first_month": f"{int(first['Year']):04d}-{int(first['Month']):02d}",
        "last_month": f"{int(last['Year']):04d}-{int(last['Month']):02d}",
        "missing_months": missing_months
    }

    # Save the inventory as JSON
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

    for column in columns:
        if column not in df.columns:
            raise ValueError(f"Missing column: {column}")

    cleaned = df[columns].copy()

    cleaned.columns = ["year", "month", "co2_ppm"]

    # Check that year and month are available
    if cleaned[["year", "month"]].isna().any().any():
        raise ValueError("Year or month is missing!")

    # Check that months are between 1 and 12
    if not cleaned["month"].between(1, 12).all():
        raise ValueError("Invalid month!")

    # Check for duplicate dates
    if cleaned.duplicated(["year", "month"]).any():
        raise ValueError("Duplicate year and month!")

    # Remove rows without CO2 measurements
    cleaned = cleaned.dropna(subset=["co2_ppm"]).copy()

    # Check CO2 values
    cleaned["co2_ppm"] = pd.to_numeric(
        cleaned["co2_ppm"], errors="raise"
    )

    values = cleaned["co2_ppm"].to_numpy(dtype=float)

    if not np.isfinite(values).all():
        raise ValueError("CO2 values must be finite!")

    if (values <= 0).any():
        raise ValueError("CO2 values must be positive!")

    # Sort the observations by date
    cleaned = cleaned.sort_values(
        ["year", "month"]
    ).reset_index(drop=True)

    return cleaned


def main():

    # Check the original dataset
    source_hash = verify_checksum(RAW_PATH)

    # Read and clean the data
    raw = pd.read_csv(RAW_PATH)
    cleaned = clean_observations(raw)

    # Create the output folder if needed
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

    # Find the first and last months
    dates = raw[["Year", "Month"]].dropna().sort_values(
        ["Year", "Month"]
    )

    first = dates.iloc[0]
    last = dates.iloc[-1]

    # Store information about the dataset
    inventory = {
        "source_sha256": source_hash,
        "raw_rows": int(len(raw)),
        "observed_rows": int(len(cleaned)),
        "missing_rows": int(len(raw) - len(cleaned)),
        "first_month": f"{int(first['Year']):04d}-{int(first['Month']):02d}",
        "last_month": f"{int(last['Year']):04d}-{int(last['Month']):02d}",
        "missing_months": missing_months
    }

    # Save the inventory as JSON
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

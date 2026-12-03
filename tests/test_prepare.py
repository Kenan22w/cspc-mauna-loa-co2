
import hashlib
import json

import numpy as np
import pandas as pd
import pytest

import src.prepare as prepare

from src.prepare import (
    RAW_PATH,
    verify_checksum,
    clean_observations
)


def test_checksum_valid():
    verify_checksum(RAW_PATH)


def test_clean_drops_missing_and_extra_columns():

    df = pd.DataFrame({
        "Year": [2000, 2000, 2000, 2000],
        "Month": [1, 2, 3, 4],
        "Carbon Dioxide (ppm)": [
            370.1, np.nan, 372.0, 373.1
        ],
        "Carbon Dioxide Fit (ppm)": [
            370.1, 371.0, 372.0, 373.1
        ]
    })

    result = clean_observations(df)

    assert len(result) == 3
    assert list(result.columns) == [
        "year", "month", "co2_ppm"
    ]
    assert result["month"].tolist() == [1, 3, 4]


def test_rejects_invalid_month():

    df = pd.DataFrame({
        "Year": [2000],
        "Month": [13],
        "Carbon Dioxide (ppm)": [370.0]
    })

    with pytest.raises(ValueError):
        clean_observations(df)


def test_rejects_nonpositive_co2():

    df = pd.DataFrame({
        "Year": [2000],
        "Month": [1],
        "Carbon Dioxide (ppm)": [-5.0]
    })

    with pytest.raises(ValueError):
        clean_observations(df)


def test_main_uses_measured_date_range(tmp_path, monkeypatch):

    df = pd.DataFrame({
        "Year": [2000, 2000, 2000, 2000],
        "Month": [1, 2, 3, 4],
        "Carbon Dioxide (ppm)": [
            np.nan, 370.0, 371.0, np.nan
        ]
    })

    raw_path = tmp_path / "archive.csv"
    data_path = tmp_path / "observations.csv"
    inventory_path = tmp_path / "inventory.json"

    df.to_csv(raw_path, index=False)

    file_hash = hashlib.sha256(
        raw_path.read_bytes()
    ).hexdigest()

    monkeypatch.setattr(prepare, "RAW_PATH", raw_path)
    monkeypatch.setattr(prepare, "OUT_DATA", data_path)
    monkeypatch.setattr(prepare, "OUT_INVENTORY", inventory_path)
    monkeypatch.setattr(prepare, "EXPECTED_SHA256", file_hash)

    prepare.main()

    inventory = json.loads(
        inventory_path.read_text(encoding="utf-8")
    )

    assert inventory["first_month"] == "2000-02"
    assert inventory["last_month"] == "2000-03"
    assert inventory["observed_rows"] == 2
    assert inventory["missing_rows"] == 2

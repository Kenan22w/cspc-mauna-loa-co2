
import numpy as np
import pandas as pd
import pytest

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

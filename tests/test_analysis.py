
import numpy as np
import pandas as pd
import pytest

from pathlib import Path

from src.analysis import (
    eligible_origins,
    evaluate_origin,
    grid_sensitivity,
    gain_percent
)

from src.models import compute_mse_decomposition


DATA_PATH = Path("data/observations.csv")


def load_observations():
    return pd.read_csv(DATA_PATH)


def test_eligible_origins_real_data():

    df = load_observations()

    origins = eligible_origins(df)

    assert origins == [
        1977, 1982, 1987, 1992,
        1997, 2002, 2007, 2012
    ]


def test_zero_data_leakage():

    df = load_observations()

    # First evaluation using the original data
    original, _, _ = evaluate_origin(df, 2012)

    # Change all future CO2 measurements by 100 ppm
    modified = df.copy()

    future_mask = modified["year"].between(2012, 2016)

    modified.loc[future_mask, "co2_ppm"] += 100.0

    # Evaluate again with changed future observations
    changed, _, _ = evaluate_origin(modified, 2012)

    # Predictions must remain exactly the same
    for model in ["q0", "q1", "q2", "drift"]:

        assert np.allclose(
            original[model].to_numpy(),
            changed[model].to_numpy(),
            rtol=0,
            atol=0
        )


def test_mse_identity_on_window():

    df = load_observations()

    predictions, _, _ = evaluate_origin(df, 2012)

    scores = compute_mse_decomposition(
        predictions, "q2"
    )

    total_mse = scores["rmse_ppm"] ** 2

    separated_mse = (
        scores["level_rmse_ppm"] ** 2
        + scores["within_year_rmse_ppm"] ** 2
    )

    assert separated_mse == pytest.approx(
        total_mse, abs=1e-10
    )


def test_grid_sensitivity_five_alignments():

    df = load_observations()

    grid = grid_sensitivity(
        df, last_year=2016
    )

    assert len(grid) == 5

    assert grid["last_year"].tolist() == [
        2016, 2015, 2014, 2013, 2012
    ]

    assert (
        grid["q2_vs_q0_gain_pct"] > 40
    ).all()


import numpy as np
import pandas as pd
import pytest

from src.models import (
    build_features,
    fit_harmonic_model,
    predict_harmonic_model,
    forecast_seasonal_drift,
    complete_years,
    longest_complete_run,
    compute_amplitude_spectrum,
    compute_seasonal_cycle,
    compute_error_metrics,
    compute_mse_decomposition
)


def make_monthly_data(start_year, end_year):

    rows = []

    for year in range(start_year, end_year + 1):
        for month in range(1, 13):

            t = (year - 2000) + (month - 0.5) / 12
            u = 2 * np.pi * (month - 1) / 12

            co2 = (
                350
                + 0.8 * t
                + 0.01 * t ** 2
                + 2.8 * np.cos(u)
                + 0.8 * np.cos(2 * u)
            )

            rows.append({
                "year": year,
                "month": month,
                "co2_ppm": co2
            })

    return pd.DataFrame(rows)


def test_build_features():

    df = make_monthly_data(2000, 2000)

    X0 = build_features(df["year"], df["month"], 0)
    X1 = build_features(df["year"], df["month"], 1)
    X2 = build_features(df["year"], df["month"], 2)

    assert X0.shape == (12, 2)
    assert X1.shape == (12, 4)
    assert X2.shape == (12, 6)


def test_build_features_rejects_invalid_harmonics():

    with pytest.raises(ValueError):
        build_features([2000], [1], 3)


def test_fit_and_predict_harmonic_model():

    train = make_monthly_data(2000, 2007)
    future = make_monthly_data(2008, 2008)

    model = fit_harmonic_model(train, harmonics=2)

    predictions = predict_harmonic_model(
        model, future, harmonics=2
    )

    assert len(predictions) == 12
    assert np.isfinite(predictions).all()
    assert predictions == pytest.approx(
        future["co2_ppm"].to_numpy(), abs=1e-8
    )


def test_fit_model_rejects_too_few_observations():

    df = make_monthly_data(2000, 2000).iloc[:3]

    with pytest.raises(ValueError):
        fit_harmonic_model(df, harmonics=2)


def test_forecast_seasonal_drift():

    rows = []

    for year in range(2000, 2010):
        for month in range(1, 13):

            u = 2 * np.pi * (month - 1) / 12

            co2 = (
                350
                + 2 * (year - 2000)
                + 3 * np.cos(u)
            )

            rows.append({
                "year": year,
                "month": month,
                "co2_ppm": co2
            })

    train = pd.DataFrame(rows)

    future = pd.DataFrame({
        "year": [2010, 2010],
        "month": [1, 2],
        "co2_ppm": [0.0, 0.0]
    })

    predictions, drift = forecast_seasonal_drift(
        train, future
    )

    assert drift == pytest.approx(2.0)
    assert len(predictions) == 2
    assert np.isfinite(predictions).all()


def test_forecast_rejects_incomplete_years():

    train = make_monthly_data(2000, 2009)

    train = train[
        ~((train["year"] == 2009) & (train["month"] == 12))
    ]

    future = make_monthly_data(2010, 2010)

    with pytest.raises(ValueError):
        forecast_seasonal_drift(train, future)


def test_complete_years():

    df = make_monthly_data(2000, 2002)

    df = df[
        ~((df["year"] == 2001) & (df["month"] == 12))
    ]

    result = complete_years(df)

    assert result.tolist() == [2000, 2002]


def test_longest_complete_run():

    first = make_monthly_data(2000, 2001)
    second = make_monthly_data(2003, 2005)
    third = make_monthly_data(2007, 2007)

    df = pd.concat(
        [first, second, third],
        ignore_index=True
    )

    result = longest_complete_run(df)

    assert result["year"].min() == 2003
    assert result["year"].max() == 2005
    assert len(result) == 36


def test_longest_complete_run_rejects_empty_data():

    df = pd.DataFrame(
        columns=["year", "month", "co2_ppm"]
    )

    with pytest.raises(ValueError):
        longest_complete_run(df)


def test_compute_amplitude_spectrum():

    df = make_monthly_data(2000, 2011)

    spectrum, segment = compute_amplitude_spectrum(df)

    assert len(segment) == 144
    assert list(spectrum.columns) == [
        "cycles_per_year", "amplitude_ppm"
    ]

    peaks = (
        spectrum[spectrum["cycles_per_year"] > 0]
        .nlargest(2, "amplitude_ppm")
        .sort_values("cycles_per_year")
    )

    assert peaks["cycles_per_year"].tolist() == pytest.approx([1.0, 2.0])
    assert peaks["amplitude_ppm"].tolist() == pytest.approx([2.8, 0.8], abs=0.01)

    assert np.isfinite(
        spectrum["amplitude_ppm"]
    ).all()


def test_compute_seasonal_cycle():

    segment = make_monthly_data(2000, 2007)

    model = fit_harmonic_model(
        segment, harmonics=2
    )

    result = compute_seasonal_cycle(
        segment, model
    )

    assert len(result) == 12

    assert result["month"].tolist() == list(
        range(1, 13)
    )

    assert np.isfinite(
        result["seasonal_ppm"]
    ).all()

    assert result["observed_mean_ppm"].to_numpy() == pytest.approx(
        result["seasonal_ppm"].to_numpy(), abs=1e-6
    )


def test_compute_error_metrics():

    actual = np.array([1.0, 2.0, 3.0])
    predicted = np.array([2.0, 2.0, 5.0])

    result = compute_error_metrics(
        actual, predicted
    )

    assert result["rmse_ppm"] == pytest.approx(
        np.sqrt(5 / 3)
    )

    assert result["mae_ppm"] == pytest.approx(1.0)

    assert result["bias_ppm"] == pytest.approx(1.0)


def test_compute_mse_decomposition():

    df = pd.DataFrame({
        "origin": ["A", "A", "A", "A"],
        "year": [2020, 2020, 2021, 2021],
        "co2_ppm": [10.0, 10.0, 10.0, 10.0],
        "prediction": [10.0, 12.0, 12.0, 14.0]
    })

    result = compute_mse_decomposition(
        df, "prediction"
    )

    assert result["rmse_ppm"] == pytest.approx(
        np.sqrt(6)
    )

    assert result["mae_ppm"] == pytest.approx(2.0)

    assert result["bias_ppm"] == pytest.approx(2.0)

    assert result["level_rmse_ppm"] == pytest.approx(
        np.sqrt(5)
    )

    assert result["within_year_rmse_ppm"] == pytest.approx(
        1.0
    )

from pathlib import Path
import json

import numpy as np
import pandas as pd
from scipy.stats import shapiro

# Support both running this file directly and importing it in pytest
try:
    from .models import (
        complete_years,
        fit_harmonic_model,
        predict_harmonic_model,
        forecast_seasonal_drift,
        compute_mse_decomposition,
        compute_error_metrics,
        compute_amplitude_spectrum,
        compute_seasonal_cycle
    )
except ImportError:
    from models import (
        complete_years,
        fit_harmonic_model,
        predict_harmonic_model,
        forecast_seasonal_drift,
        compute_mse_decomposition,
        compute_error_metrics,
        compute_amplitude_spectrum,
        compute_seasonal_cycle
    )


DATA_PATH = Path("data/observations.csv")
RESULTS_DIR = Path("results")

HORIZON = 5
DRIFT_YEARS = 10

MODELS = ["q0", "q1", "q2", "drift"]


def eligible_origins(df, horizon=HORIZON,
                     drift_years=DRIFT_YEARS):
    """
    Return forecast origins with complete training and test periods.
    """

    if horizon <= 0 or drift_years <= 0:
        raise ValueError("Horizon and drift years must be positive!")

    years = complete_years(df)

    if len(years) == 0:
        return []

    available_years = set(years.tolist())

    latest_origin = int(years.max()) - horizon + 1

    origins = []
    origin = latest_origin

    # Move backwards in five-year steps
    while origin - drift_years >= int(years.min()):

        training_years = range(
            origin - drift_years, origin
        )

        testing_years = range(
            origin, origin + horizon
        )

        training_complete = all(
            year in available_years
            for year in training_years
        )

        testing_complete = all(
            year in available_years
            for year in testing_years
        )

        if training_complete and testing_complete:
            origins.append(int(origin))

        origin -= horizon

    return sorted(origins)


def evaluate_origin(df, origin, horizon=HORIZON):
    """
    Train four models before origin and evaluate the next five years.
    """

    train = df[df["year"] < origin].copy()

    future = df[
        df["year"].between(origin, origin + horizon - 1)
    ].copy()

    required_train_years = set(
        range(origin - DRIFT_YEARS, origin)
    )

    required_future_years = set(
        range(origin, origin + horizon)
    )

    if not required_train_years.issubset(
        set(complete_years(train).tolist())
    ):
        raise ValueError("Training period is incomplete!")

    if not required_future_years.issubset(
        set(complete_years(future).tolist())
    ):
        raise ValueError("Testing period is incomplete!")

    future = future.sort_values(
        ["year", "month"]
    ).reset_index(drop=True)

    if len(future) != horizon * 12:
        raise ValueError("Unexpected number of future observations!")

    future["origin"] = int(origin)

    scores = []
    coefficients = []

    # Fit the three harmonic models
    for harmonics in range(3):

        model_name = f"q{harmonics}"

        model = fit_harmonic_model(
            train, harmonics
        )

        future[model_name] = predict_harmonic_model(
            model, future, harmonics
        )

        coefficient_row = {
            "origin": int(origin),
            "model": model_name,
            "intercept": float(model.intercept_),
            "drift_slope_ppm_per_year": np.nan
        }

        # Store coefficients in separate columns
        for i in range(6):
            if i < len(model.coef_):
                coefficient_row[f"coef_{i}"] = float(
                    model.coef_[i]
                )
            else:
                coefficient_row[f"coef_{i}"] = np.nan

        coefficients.append(coefficient_row)

        score = compute_mse_decomposition(
            future, model_name
        )

        scores.append({
            "origin": int(origin),
            "model": model_name,
            **score
        })

    # Fit the seasonal repeat plus drift model
    drift_predictions, drift_slope = forecast_seasonal_drift(
        train, future
    )

    future["drift"] = drift_predictions

    drift_score = compute_mse_decomposition(
        future, "drift"
    )

    scores.append({
        "origin": int(origin),
        "model": "drift",
        **drift_score
    })

    coefficients.append({
        "origin": int(origin),
        "model": "drift",
        "intercept": np.nan,
        "coef_0": np.nan,
        "coef_1": np.nan,
        "coef_2": np.nan,
        "coef_3": np.nan,
        "coef_4": np.nan,
        "coef_5": np.nan,
        "drift_slope_ppm_per_year": drift_slope
    })

    return future, scores, coefficients


def gain_percent(pred_df):
    """
    Calculate the percentage RMSE improvement of q2 over q0.
    """

    matched = pred_df.dropna(
        subset=["co2_ppm", "q0", "q2"]
    )

    if matched.empty:
        raise ValueError("No matching predictions found!")

    q0_rmse = compute_error_metrics(
        matched["co2_ppm"], matched["q0"]
    )["rmse_ppm"]

    q2_rmse = compute_error_metrics(
        matched["co2_ppm"], matched["q2"]
    )["rmse_ppm"]

    if q0_rmse == 0:
        raise ValueError("Cannot calculate gain when q0 RMSE is zero!")

    return float(100 * (1 - q2_rmse / q0_rmse))


def grid_sensitivity(df, last_year, horizon=HORIZON):
    """
    Repeat the evaluation with five different five-year alignments.
    """

    results = []

    for shift in range(5):

        ending_year = last_year - shift

        # Use only observations up to this ending year
        data = df[df["year"] <= ending_year].copy()

        origins = eligible_origins(
            data, horizon=horizon
        )

        if len(origins) == 0:
            raise ValueError("No eligible origins for this grid!")

        predictions = []

        for origin in origins:

            future, _, _ = evaluate_origin(
                data, origin, horizon
            )

            predictions.append(future)

        pooled = pd.concat(
            predictions, ignore_index=True
        )

        row = {
            "last_year": int(ending_year),
            "grid_shift": int(shift),
            "origins": ",".join(map(str, origins)),
            "number_of_origins": len(origins),
            "test_months": len(pooled)
        }

        # Calculate the pooled metrics for all four models
        for model_name in MODELS:

            metrics = compute_error_metrics(
                pooled["co2_ppm"],
                pooled[model_name]
            )

            for metric_name, value in metrics.items():
                row[f"{model_name}_{metric_name}"] = value

        row["q2_vs_q0_gain_pct"] = gain_percent(pooled)

        results.append(row)

    return pd.DataFrame(results)


def error_diagnostics(predictions_df):
    """
    Check normality and lag-1 autocorrelation of pooled q2 errors.
    """

    ordered = predictions_df.sort_values(
        ["origin", "year", "month"]
    )

    errors = (
        ordered["q2"] - ordered["co2_ppm"]
    ).to_numpy(dtype=float)

    if len(errors) < 3:
        raise ValueError("At least three errors are required!")

    if not np.isfinite(errors).all():
        raise ValueError("Errors must be finite!")

    normality = shapiro(errors)

    # Compare each error with the error immediately before it
    previous = errors[:-1]
    following = errors[1:]

    if np.std(previous) == 0 or np.std(following) == 0:
        lag1 = np.nan
    else:
        lag1 = float(
            np.corrcoef(previous, following)[0, 1]
        )

    return {
        "number_of_errors": int(len(errors)),
        "shapiro_statistic": float(normality.statistic),
        "shapiro_pvalue": float(normality.pvalue),
        "lag1_autocorrelation": lag1
    }


def main():

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            "Run python src/prepare.py before running analysis!"
        )

    df = pd.read_csv(DATA_PATH)

    # Find all eligible five-year forecast origins
    origins = eligible_origins(df)

    if len(origins) == 0:
        raise ValueError("No eligible forecast origins found!")

    print("Eligible origins:", origins)

    prediction_parts = []
    score_rows = []
    coefficient_rows = []

    # Evaluate every eligible origin
    for origin in origins:

        future, scores, coefficients = evaluate_origin(
            df, origin
        )

        prediction_parts.append(future)
        score_rows.extend(scores)
        coefficient_rows.extend(coefficients)

    predictions = pd.concat(
        prediction_parts, ignore_index=True
    )

    predictions = predictions.sort_values(
        ["origin", "year", "month"]
    ).reset_index(drop=True)

    predictions = predictions[
        ["origin", "year", "month", "co2_ppm",
         "q0", "q1", "q2", "drift"]
    ]

    metrics = pd.DataFrame(score_rows)

    coefficients = pd.DataFrame(coefficient_rows)

    # Create the results directory
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # Save monthly predictions
    predictions.to_csv(
        RESULTS_DIR / "predictions.csv", index=False
    )

    # Save scores for every origin and model
    metrics.to_csv(
        RESULTS_DIR / "metrics.csv", index=False
    )

    # Calculate pooled metrics across all forecast months
    pooled_rows = []

    for model_name in MODELS:

        score = compute_mse_decomposition(
            predictions, model_name
        )

        pooled_rows.append({
            "model": model_name,
            **score
        })

    pooled = pd.DataFrame(pooled_rows)

    pooled.to_csv(
        RESULTS_DIR / "pooled.csv", index=False
    )

    # Calculate errors separately for every year and model
    annual_rows = []

    for (origin, year), group in predictions.groupby(
        ["origin", "year"]
    ):

        for model_name in MODELS:

            score = compute_error_metrics(
                group["co2_ppm"],
                group[model_name]
            )

            annual_rows.append({
                "origin": int(origin),
                "year": int(year),
                "model": model_name,
                **score
            })

    annual = pd.DataFrame(annual_rows)

    annual.to_csv(
        RESULTS_DIR / "annual.csv", index=False
    )

    # Save model coefficients
    coefficients.to_csv(
        RESULTS_DIR / "coefficients.csv", index=False
    )

    # Calculate the spectrum and seasonal cycle using data before 2012
    reference_train = df[df["year"] < 2012].copy()

    spectrum, segment = compute_amplitude_spectrum(
        reference_train
    )

    spectrum.to_csv(
        RESULTS_DIR / "spectrum.csv", index=False
    )

    seasonal_model = fit_harmonic_model(
        segment, harmonics=2
    )

    cycle = compute_seasonal_cycle(
        segment, seasonal_model
    )

    cycle.to_csv(
        RESULTS_DIR / "cycle.csv", index=False
    )

    # Repeat forecasts with five different grid alignments
    last_year = int(complete_years(df).max())

    grid = grid_sensitivity(
        df, last_year=last_year
    )

    grid.to_csv(
        RESULTS_DIR / "grid_sensitivity.csv", index=False
    )

    # Calculate pooled error diagnostics
    diagnostics = error_diagnostics(predictions)

    # Calculate leave-one-origin-out gains
    loo_gains = []

    for origin in origins:

        remaining = predictions[
            predictions["origin"] != origin
        ]

        loo_gains.append(gain_percent(remaining))

    # Find the improvement of q2 over q0
    pooled_gain = gain_percent(predictions)

    q2_row = pooled[
        pooled["model"] == "q2"
    ].iloc[0]

    level_share = (
        q2_row["level_rmse_ppm"] ** 2
        / q2_row["rmse_ppm"] ** 2
    ) * 100

    # Find the strongest non-zero FFT frequency
    positive_spectrum = spectrum[
        spectrum["cycles_per_year"] > 0
    ]

    peak = positive_spectrum.loc[
        positive_spectrum["amplitude_ppm"].idxmax()
    ]

    # Find the strongest and weakest seasonal months
    peak_month = int(
        cycle.loc[cycle["seasonal_ppm"].idxmax(), "month"]
    )

    trough_month = int(
        cycle.loc[cycle["seasonal_ppm"].idxmin(), "month"]
    )

    seasonal_range = float(
        cycle["seasonal_ppm"].max()
        - cycle["seasonal_ppm"].min()
    )

    # Create the final project summary
    summary = {
        "origins": [int(origin) for origin in origins],
        "number_of_origins": len(origins),
        "prediction_rows": int(len(predictions)),
        "pooled_gain_percent": pooled_gain,
        "leave_one_window_out_gain_min_percent": float(
            min(loo_gains)
        ),
        "leave_one_window_out_gain_max_percent": float(
            max(loo_gains)
        ),
        "q2_level_error_share_percent": float(level_share),
        "fft_peak_cycles_per_year": float(
            peak["cycles_per_year"]
        ),
        "fft_peak_amplitude_ppm": float(
            peak["amplitude_ppm"]
        ),
        "seasonal_peak_month": peak_month,
        "seasonal_trough_month": trough_month,
        "seasonal_range_ppm": seasonal_range,
        "shapiro_wilk_statistic": diagnostics[
            "shapiro_statistic"
        ],
        "shapiro_wilk_pvalue": diagnostics[
            "shapiro_pvalue"
        ],
        "q2_error_lag1_autocorrelation": diagnostics[
            "lag1_autocorrelation"
        ],
        "pooled_metrics": pooled.to_dict(orient="records")
    }

    (RESULTS_DIR / "summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8"
    )

    print("\nAnalysis completed!")
    print("Forecast origins:", len(origins))
    print("Prediction rows:", len(predictions))
    print("Metric rows:", len(metrics))
    print("Pooled q2 gain:", round(pooled_gain, 2), "%")
    print("Results saved in:", RESULTS_DIR)


if __name__ == "__main__":
    main()
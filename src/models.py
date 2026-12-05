import numpy as np
import pandas as pd

from scipy.stats import linregress
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error


CENTER_YEAR = 1985
DRIFT_YEARS = 10

MODEL_NAMES = {
    "q0": "Quadratic trend",
    "q1": "Trend + annual",
    "q2": "Trend + two harmonics",
    "drift": "Seasonal repeat + drift"
}


def build_features(year, month, harmonics):

    if harmonics not in (0, 1, 2):
        raise ValueError("Harmonics must be 0, 1, or 2!")

    year = np.asarray(year, dtype=float)
    month = np.asarray(month, dtype=float)

    if year.shape != month.shape:
        raise ValueError("Year and month arrays must have the same shape!")

    if not np.isfinite(year).all() or not np.isfinite(month).all():
        raise ValueError("Year and month must be finite!")

    if not ((month >= 1) & (month <= 12)).all():
        raise ValueError("Months must be between 1 and 12!")

    # Time measured in years, centered around 1985
    t = (year - CENTER_YEAR) + (month - 0.5) / 12.0

    # Position within the annual cycle
    u = 2 * np.pi * (month - 1) / 12.0

    cols = [t, t ** 2]

    # Add annual and higher seasonal harmonics
    for k in range(1, harmonics + 1):
        cols.append(np.cos(k * u))
        cols.append(np.sin(k * u))

    return np.column_stack(cols)


def fit_harmonic_model(train_df, harmonics):

    X = build_features(
        train_df["year"],
        train_df["month"],
        harmonics
    )

    y = train_df["co2_ppm"].to_numpy(dtype=float)

    if len(train_df) <= X.shape[1]:
        raise ValueError("Not enough observations to fit the model!")

    if not np.isfinite(y).all():
        raise ValueError("Training data contains non-finite CO2 values!")

    model = LinearRegression(fit_intercept=True)
    model.fit(X, y)

    return model


def predict_harmonic_model(model, future_df, harmonics):

    X_future = build_features(
        future_df["year"],
        future_df["month"],
        harmonics
    )

    return model.predict(X_future)


def forecast_seasonal_drift(
    train_df,
    future_df,
    drift_years=DRIFT_YEARS
):

    if drift_years < 2:
        raise ValueError("At least two years are required!")

    if train_df.empty or future_df.empty:
        raise ValueError("Training and future data cannot be empty!")

    last_year = int(train_df["year"].max())

    years = np.arange(
        last_year - drift_years + 1,
        last_year + 1
    )

    # Arrange the last ten years into a year-by-month table
    decade = train_df.pivot(
        index="year",
        columns="month",
        values="co2_ppm"
    )

    decade = decade.reindex(
        index=years,
        columns=range(1, 13)
    )

    # Every year must have all twelve measurements
    if decade.isna().any().any():
        raise ValueError("The last ten years must be complete!")

    values = decade.to_numpy(dtype=float)

    if not np.isfinite(values).all():
        raise ValueError("Annual data must be finite!")

    # Calculate annual means
    annual_means = decade.mean(axis=1).to_numpy(dtype=float)

    # Calculate long-term annual drift using linear regression
    result = linregress(years, annual_means)

    drift = float(result.slope)

    future_years = future_df["year"].to_numpy(dtype=int)
    future_months = future_df["month"].to_numpy(dtype=int)

    if not ((future_months >= 1) & (future_months <= 12)).all():
        raise ValueError("Invalid future month!")

    # Repeat the last year's seasonal pattern and add the drift
    seasonal_values = np.array([
        decade.loc[last_year, month]
        for month in future_months
    ])

    predictions = seasonal_values + (
        future_years - last_year
    ) * drift

    return predictions, drift


def complete_years(df):

    years = []

    for year, group in df.groupby("year"):

        months = pd.to_numeric(
            group["month"], errors="coerce"
        ).to_numpy(dtype=float)

        co2 = pd.to_numeric(
            group["co2_ppm"], errors="coerce"
        ).to_numpy(dtype=float)

        # A complete year must have all twelve unique months
        if len(group) != 12:
            continue

        if not np.isfinite(months).all():
            continue

        if not np.array_equal(
            np.sort(months), np.arange(1, 13)
        ):
            continue

        if not np.isfinite(co2).all():
            continue

        years.append(int(year))

    return np.array(sorted(years), dtype=int)


def longest_complete_run(df):

    years = complete_years(df)

    if len(years) == 0:
        raise ValueError("No complete years found!")

    best_start = years[0]
    best_end = years[0]

    current_start = years[0]
    current_end = years[0]

    # Find the longest sequence of consecutive years
    for year in years[1:]:

        if year == current_end + 1:
            current_end = year

        else:
            if current_end - current_start > best_end - best_start:
                best_start = current_start
                best_end = current_end

            current_start = year
            current_end = year

    # Check the final sequence
    if current_end - current_start > best_end - best_start:
        best_start = current_start
        best_end = current_end

    result = df[
        df["year"].between(best_start, best_end)
    ].copy()

    return result.sort_values(
        ["year", "month"]
    ).reset_index(drop=True)


def compute_amplitude_spectrum(train_df):

    # FFT requires evenly spaced monthly measurements
    segment = longest_complete_run(train_df)

    # Remove the quadratic trend before calculating FFT
    trend_model = fit_harmonic_model(segment, harmonics=0)

    trend = predict_harmonic_model(
        trend_model, segment, harmonics=0
    )

    detrended = (
        segment["co2_ppm"].to_numpy(dtype=float) - trend
    )

    n = len(detrended)

    # Fourier transform
    X = np.fft.fft(detrended)

    # Monthly sampling frequency: 12 measurements per year
    freqs = np.fft.fftfreq(n, d=1 / 12)

    # Keep non-negative frequencies
    positive = freqs >= 0

    positive_freqs = freqs[positive]
    amplitudes = np.abs(X[positive]) / n

    # Double positive frequencies with negative mirror partners
    # The Nyquist frequency at 6 cycles/year is not doubled
    double = (
        (positive_freqs > 0) &
        (positive_freqs < 6)
    )

    amplitudes[double] *= 2

    spectrum = pd.DataFrame({
        "cycles_per_year": positive_freqs,
        "amplitude_ppm": amplitudes
    })

    return spectrum, segment



def compute_seasonal_cycle(segment_df, model_q2):

    X_segment = build_features(
        segment_df["year"],
        segment_df["month"],
        harmonics=2
    )

    observed = segment_df["co2_ppm"].to_numpy(dtype=float)

    # Calculate the trend component
    trend = (
        model_q2.intercept_ +
        X_segment[:, :2] @ model_q2.coef_[:2]
    )

    # Calculate only the seasonal harmonic component
    harmonic_part = (
        X_segment[:, 2:] @ model_q2.coef_[2:]
    )

    # Remove the trend from observed measurements
    residual = observed - trend

    # Remove each year's average residual
    year_means = (
        pd.Series(residual)
        .groupby(segment_df["year"].to_numpy())
        .transform("mean")
        .to_numpy()
    )

    seasonal_residual = residual - year_means

    # Calculate statistics for each calendar month
    monthly_data = segment_df[
        ["month", "co2_ppm"]
    ].copy()

    monthly_data["seasonal_residual"] = seasonal_residual
    monthly_data["seasonal_ppm"] = harmonic_part

    statistics = monthly_data.groupby("month").agg(
        seasonal_ppm=("seasonal_ppm", "mean"),
        observed_mean_ppm=("co2_ppm", "mean"),
        q25_ppm=("seasonal_residual", lambda x: x.quantile(0.25)),
        q75_ppm=("seasonal_residual", lambda x: x.quantile(0.75))
    )

    result = statistics.reset_index()

    return result


def compute_error_metrics(y_true, y_pred):

    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)

    if y_true.shape != y_pred.shape or len(y_true) == 0:
        raise ValueError("Prediction and observation shapes must match!")

    return {
        "rmse_ppm": float(
            np.sqrt(mean_squared_error(y_true, y_pred))
        ),
        "mae_ppm": float(
            mean_absolute_error(y_true, y_pred)
        ),
        "bias_ppm": float(
            np.mean(y_pred - y_true)
        )
    }


def compute_mse_decomposition(df, pred_col):

    if pred_col not in df.columns:
        raise ValueError("Prediction column does not exist!")

    required = ["year", "co2_ppm", pred_col]

    for column in required:
        if column not in df.columns:
            raise ValueError(f"Missing column: {column}")

    if df.empty:
        raise ValueError("Cannot calculate errors on empty data!")

    errors = (
        df[pred_col].to_numpy(dtype=float) -
        df["co2_ppm"].to_numpy(dtype=float)
    )

    if not np.isfinite(errors).all():
        raise ValueError("Errors must be finite!")

    # Group by forecast origin and year when available
    if "origin" in df.columns:
        group_columns = ["origin", "year"]
    else:
        group_columns = ["year"]

    group_errors = pd.DataFrame({
        "error": errors
    }, index=df.index)

    for column in group_columns:
        group_errors[column] = df[column].to_numpy()

    # Mean error for each group
    group_means = (
        group_errors.groupby(group_columns)["error"]
        .transform("mean")
        .to_numpy()
    )

    # Level and within-year components
    level_mse = np.mean(group_means ** 2)

    within_errors = errors - group_means

    within_year_mse = np.mean(within_errors ** 2)

    metrics = compute_error_metrics(
        df["co2_ppm"],
        df[pred_col]
    )

    return {
        **metrics,
        "level_rmse_ppm": float(np.sqrt(level_mse)),
        "within_year_rmse_ppm": float(np.sqrt(within_year_mse))
    }

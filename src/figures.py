
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


DATA = Path("data/observations.csv")
RESULTS = Path("results")
FIGURES = RESULTS / "figures"

COLORS = {
    "observed": "#333333",
    "q0": "#777777",
    "q1": "#E69F00",
    "q2": "#0072B2",
    "drift": "#009E73"
}

MONTHS = [
    "Jan", "Feb", "Mar", "Apr",
    "May", "Jun", "Jul", "Aug",
    "Sep", "Oct", "Nov", "Dec"
]


def decimal_year(df):
    return df["year"] + (df["month"] - 0.5) / 12.0


def load_data():

    files = {
        "observations": DATA,
        "coefficients": RESULTS / "coefficients.csv",
        "spectrum": RESULTS / "spectrum.csv",
        "cycle": RESULTS / "cycle.csv",
        "predictions": RESULTS / "predictions.csv",
        "metrics": RESULTS / "metrics.csv"
    }

    for name, path in files.items():
        if not path.exists():
            raise FileNotFoundError(
                f"Required file is missing: {path}"
            )

    data = {}

    for name, path in files.items():
        data[name] = pd.read_csv(path)

    return data


def make_record_figure(data):

    observations = data["observations"]
    coefficients = data["coefficients"]


    selected = coefficients[
        (coefficients["origin"] == 2012) &
        (coefficients["model"] == "q2")
    ]

    if len(selected) != 1:
        raise ValueError("Cannot find the q2 coefficients for 2012!")

    model = selected.iloc[0]

    record = observations[
        observations["year"] <= 2016
    ].copy()

    record["decimal_year"] = decimal_year(record)


    training = record[
        record["year"] <= 2011
    ].copy()

    t = (
        training["year"] - 1985
        + (training["month"] - 0.5) / 12.0
    )

    trend = (
        model["intercept"]
        + model["coef_0"] * t
        + model["coef_1"] * t ** 2
    )

    fig, ax = plt.subplots(figsize=(6.5, 3.5))

    ax.plot(
        record["decimal_year"],
        record["co2_ppm"],
        color=COLORS["observed"],
        linewidth=0.8,
        label="Monthly observations"
    )

    ax.plot(
        training["decimal_year"],
        trend,
        color=COLORS["q2"],
        linewidth=2,
        label="Fitted quadratic trend (q2)"
    )

    ax.axvspan(
        2012, 2017,
        color=COLORS["q1"],
        alpha=0.15,
        label="Forecast period (2012-2016)"
    )

    ax.set_xlabel("Year")
    ax.set_ylabel("Atmospheric CO₂ (ppm)")
    ax.set_title("Mauna Loa atmospheric CO₂ record")

    ax.grid(alpha=0.25)
    ax.legend(frameon=False, fontsize=9)

    fig.tight_layout()

    fig.savefig(
        FIGURES / "record.pdf",
        format="pdf",
        bbox_inches="tight",
        dpi=300
    )

    plt.close(fig)


def make_diagnostics_figure(data):

    spectrum = data["spectrum"]
    cycle = data["cycle"].sort_values("month")

    fig, axes = plt.subplots(
        1, 2,
        figsize=(10, 4)
    )


    ax = axes[0]

    positive = spectrum[
        (spectrum["cycles_per_year"] > 0) &
        (spectrum["cycles_per_year"] <= 6)
    ].copy()

    ax.plot(
        positive["cycles_per_year"],
        positive["amplitude_ppm"],
        color=COLORS["q2"],
        linewidth=1.2
    )


    for frequency in [1.0, 2.0]:

        peak = positive.iloc[
            (positive["cycles_per_year"]-frequency)
            .abs()
            .argmin()
        ]

        ax.scatter(
            peak["cycles_per_year"],
            peak["amplitude_ppm"],
            color=COLORS["q1"],
            zorder=3
        )

        unit = "cycle/yr" if frequency == 1.0 else "cycles/yr"

        ax.annotate(
            f'{frequency:.0f} {unit}\n'
            f'{peak["amplitude_ppm"]:.2f} ppm',
            xy=(
                peak["cycles_per_year"],
                peak["amplitude_ppm"]
            ),
            xytext=(-18, 10),
            textcoords="offset points",
            fontsize=8
        )

    ax.set_xlim(0, 6)
    ax.set_ylim(-0.1, 3.35)
    ax.set_xlabel("Frequency (cycles/year)")
    ax.set_ylabel("Amplitude (ppm)")
    ax.set_title("A. Fourier spectrum")
    ax.grid(alpha=0.25)


    ax = axes[1]

    month = cycle["month"].to_numpy()


    observed_offset = (
        cycle["observed_mean_ppm"]
    )

    ax.fill_between(
        month,
        cycle["q25_ppm"],
        cycle["q75_ppm"],
        color=COLORS["q1"],
        alpha=0.25,
        label="Observed IQR"
    )

    ax.plot(
        month,
        cycle["seasonal_ppm"],
        color=COLORS["q2"],
        linewidth=2,
        marker="o",
        markersize=3,
        label="Two-harmonic model"
    )

    ax.scatter(
        month,
        observed_offset,
        color=COLORS["observed"],
        s=22,
        marker="s",
        label="Observed monthly mean offset",
        zorder=3
    )

    ax.axhline(
        0,
        color="gray",
        linestyle="--",
        linewidth=0.8
    )

    ax.set_xticks(month)
    ax.set_xticklabels(MONTHS)

    ax.set_xlabel("Calendar month")
    ax.set_ylabel("Seasonal CO₂ offset (ppm)")
    ax.set_title("B. Seasonal cycle")

    ax.grid(alpha=0.25)
    ax.legend(frameon=False, fontsize=8)

    fig.tight_layout()

    fig.savefig(
        FIGURES / "diagnostics.pdf",
        format="pdf",
        bbox_inches="tight",
        dpi=300
    )

    plt.close(fig)


def make_forecast_figure(data):

    predictions = data["predictions"]
    metrics = data["metrics"]

    fig, axes = plt.subplots(
        1, 2,
        figsize=(10, 4)
    )

    ax = axes[0]

    future = predictions[
        predictions["origin"] == 2012
    ].copy()

    future = future.sort_values(
        ["year", "month"]
    )

    if future.empty:
        raise ValueError("No predictions found for origin 2012!")

    x = decimal_year(future)

    ax.plot(
        x,
        future["co2_ppm"],
        color=COLORS["observed"],
        linewidth=1.5,
        label="Observed CO₂"
    )

    ax.plot(
        x,
        future["q0"],
        color=COLORS["q0"],
        linestyle="--",
        label="q0: Quadratic trend"
    )

    ax.plot(
        x,
        future["q2"],
        color=COLORS["q2"],
        linewidth=1.5,
        label="q2: Two harmonics"
    )

    ax.plot(
        x,
        future["drift"],
        color=COLORS["drift"],
        linestyle=":",
        linewidth=1.8,
        label="Seasonal drift"
    )

    ax.set_xlabel("Year")
    ax.set_ylabel("CO₂ concentration (ppm)")
    ax.set_title("A. Forecast comparison (2012-2016)")

    ax.grid(alpha=0.25)
    ax.legend(frameon=False, fontsize=8)

    ax = axes[1]

    table = metrics.pivot(
        index="origin",
        columns="model",
        values="rmse_ppm"
    )

    for model_name in ["q0", "q1", "q2", "drift"]:

        if model_name not in table.columns:
            raise ValueError(
                f"Missing model in metrics: {model_name}"
            )

        ax.plot(
            table.index,
            table[model_name],
            marker="o",
            markersize=4,
            linewidth=1.4,
            color=COLORS[model_name],
            label=model_name
        )

    ax.set_xlabel("First forecast year (origin)")
    ax.set_ylabel("Five-year RMSE (ppm)")
    ax.set_title("B. Forecast error by origin")

    ax.grid(alpha=0.25)
    ax.legend(frameon=False, fontsize=8)

    fig.tight_layout()

    fig.savefig(
        FIGURES / "forecast.pdf",
        format="pdf",
        bbox_inches="tight",
        dpi=300
    )

    plt.close(fig)


def main():

    FIGURES.mkdir(
        parents=True,
        exist_ok=True
    )

    data = load_data()

    make_record_figure(data)
    make_diagnostics_figure(data)
    make_forecast_figure(data)

    print("Figures created successfully!")
    print("Saved in:", FIGURES)


if __name__ == "__main__":
    main()

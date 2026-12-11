
from pathlib import Path
import json

import numpy as np
import pandas as pd
from scipy.stats import shapiro, mannwhitneyu

try:
    from .models import complete_years
except ImportError:
    from models import complete_years


DATA_PATH = Path("data/observations.csv")
RESULTS_DIR = Path("results")


def main():

    # Read the cleaned CO2 observations
    df = pd.read_csv(DATA_PATH)

    # Keep complete years from 1965 to 2016
    years = complete_years(df)

    years = years[
        (years >= 1965) & (years <= 2016)
    ]

    expected_years = np.arange(1965, 2017)

    if not np.array_equal(years, expected_years):
        raise ValueError("Expected complete years from 1965 to 2016!")

    data = df[df["year"].isin(years)].copy()

    # Calculate annual mean CO2 concentration
    annual_means = data.groupby("year")["co2_ppm"].mean()

    annual_means = annual_means.reindex(years)

    # Calculate year-to-year growth
    growth = annual_means.diff()

    # Calculate growth using the numerical gradient
    gradient = np.gradient(
        annual_means.to_numpy(dtype=float),
        years
    )

    gradient = pd.Series(
        gradient,
        index=years
    )

    # Compare early and recent annual growth
    early_growth = growth.loc[1966:1985]
    recent_growth = growth.loc[1997:2016]

    early_gradient = gradient.loc[1966:1985]
    recent_gradient = gradient.loc[1997:2016]

    # Record selected yearly growth rates
    selected_growth = {}

    for year in [1992, 1993, 2016]:

        selected_growth[str(year)] = {
            "year_over_year_ppm_per_year": float(
                growth.loc[year]
            ),
            "gradient_ppm_per_year": float(
                gradient.loc[year]
            )
        }

    # Calculate seasonal amplitude for every year
    seasonal_rows = []

    for year, group in data.groupby("year"):

        peak = group.loc[group["co2_ppm"].idxmax()]
        trough = group.loc[group["co2_ppm"].idxmin()]

        seasonal_rows.append({
            "year": int(year),
            "seasonal_range_ppm": float(
                group["co2_ppm"].max()
                - group["co2_ppm"].min()
            ),
            "peak_month": int(peak["month"]),
            "trough_month": int(trough["month"])
        })

    seasonal = pd.DataFrame(seasonal_rows).set_index("year")

    # Compare the early and recent seasonal amplitudes
    early_amplitude = seasonal.loc[
        1965:1984, "seasonal_range_ppm"
    ].to_numpy()

    recent_amplitude = seasonal.loc[
        1997:2016, "seasonal_range_ppm"
    ].to_numpy()

    # Check normality of both groups
    early_normality = shapiro(early_amplitude)
    recent_normality = shapiro(recent_amplitude)

    # Compare the two groups using the Mann-Whitney U test
    comparison = mannwhitneyu(
        early_amplitude,
        recent_amplitude,
        alternative="two-sided"
    )

    # Find the most common peak and trough months
    peak_counts = seasonal["peak_month"].value_counts().sort_index()
    trough_counts = seasonal["trough_month"].value_counts().sort_index()

    common_peak = int(
        peak_counts[peak_counts == peak_counts.max()].index.min()
    )

    common_trough = int(
        trough_counts[
            trough_counts == trough_counts.max()
        ].index.min()
    )

    # Store the annual results
    annual_results = []

    for year in years:

        growth_value = growth.loc[year]

        if pd.isna(growth_value):
            growth_value = None
        else:
            growth_value = float(growth_value)

        annual_results.append({
            "year": int(year),
            "annual_mean_ppm": float(annual_means.loc[year]),
            "year_over_year_growth_ppm_per_year": growth_value,
            "gradient_ppm_per_year": float(gradient.loc[year]),
            "seasonal_range_ppm": float(
                seasonal.loc[year, "seasonal_range_ppm"]
            ),
            "peak_month": int(seasonal.loc[year, "peak_month"]),
            "trough_month": int(seasonal.loc[year, "trough_month"])
        })

    # Create the final summary
    summary = {

        "complete_years": {
            "first_year": int(years[0]),
            "last_year": int(years[-1]),
            "number_of_years": int(len(years))
        },

        "annual_growth": {
            "definition": "Difference between consecutive annual mean CO2 values",

            "early_period": {
                "years": "1966-1985",
                "mean_growth_ppm_per_year": float(
                    early_growth.mean()
                ),
                "mean_gradient_ppm_per_year": float(
                    early_gradient.mean()
                )
            },

            "recent_period": {
                "years": "1997-2016",
                "mean_growth_ppm_per_year": float(
                    recent_growth.mean()
                ),
                "mean_gradient_ppm_per_year": float(
                    recent_gradient.mean()
                )
            },

            "selected_years": selected_growth
        },

        "seasonal_amplitude": {

            "definition": "Annual maximum CO2 minus annual minimum CO2",

            "early_period": {
                "years": "1965-1984",
                "mean_amplitude_ppm": float(
                    early_amplitude.mean()
                ),
                "shapiro_statistic": float(
                    early_normality.statistic
                ),
                "shapiro_pvalue": float(
                    early_normality.pvalue
                )
            },

            "recent_period": {
                "years": "1997-2016",
                "mean_amplitude_ppm": float(
                    recent_amplitude.mean()
                ),
                "shapiro_statistic": float(
                    recent_normality.statistic
                ),
                "shapiro_pvalue": float(
                    recent_normality.pvalue
                )
            },

            "mann_whitney_statistic": float(
                comparison.statistic
            ),

            "mann_whitney_pvalue": float(
                comparison.pvalue
            ),

            "most_common_peak_month": common_peak,
            "most_common_trough_month": common_trough,

            "peak_month_counts": {
                str(int(month)): int(count)
                for month, count in peak_counts.items()
            },

            "trough_month_counts": {
                str(int(month)): int(count)
                for month, count in trough_counts.items()
            }
        },

        "annual_results": annual_results
    }

    # Create results directory if necessary
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # Save the summary
    output_path = RESULTS_DIR / "domain_summary.json"

    output_path.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8"
    )

    # Print a short summary
    print("Atmospheric domain checks completed!")
    print("Complete years: 1965-2016 (52 years)")
    print(
        "Mean annual growth: early =",
        round(early_growth.mean(), 3),
        "recent =",
        round(recent_growth.mean(), 3),
        "ppm/year"
    )
    print(
        "Growth in 1992, 1993 and 2016:",
        [round(selected_growth[str(y)]["year_over_year_ppm_per_year"], 3)
         for y in [1992, 1993, 2016]]
    )
    print(
        "Most common seasonal peak and trough:",
        common_peak,
        "and",
        common_trough
    )
    print(
        "Mann-Whitney p-value:",
        round(comparison.pvalue, 6)
    )
    print("Saved:", output_path)


if __name__ == "__main__":
    main()

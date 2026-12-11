# Mauna Loa CO2 Analysis

**Team: La Sedition**

## 1. Research Question

How accurately can long-term trends and seasonal patterns in atmospheric CO2 concentrations at Mauna Loa be modelled and forecast over five-year periods?

This project uses quadratic regression, seasonal harmonic models, Fourier analysis and a seasonal drift benchmark to study monthly atmospheric CO2 measurements.

## 2. Dataset Source

The project uses the Carbon Dioxide Levels in Atmosphere dataset from Kaggle:

https://www.kaggle.com/datasets/ucsandiego/carbon-dioxide

The original measurements were collected by the Scripps CO2 Program at Mauna Loa Observatory, Hawaii.

See [data/README.md](data/README.md) for dataset provenance, attribution, file information and preparation details.

## 3. Key Results

The rolling five-year evaluation compares four forecasting approaches: q0, q1, q2 and seasonal drift.

The current analysis results show:

- The q2 model reduces pooled RMSE by approximately 49.2% compared with q0, from 2.50 ppm to 1.27 ppm.
- The q2 model has the lowest pooled MAE, approximately 0.87 ppm.
- The seasonal drift model has a pooled RMSE of approximately 1.24 ppm, with a negative bias of approximately -0.60 ppm.
- Approximately 90.8% of q2 squared forecast error is associated with annual level differences.
- The seasonal cycle has an amplitude range of approximately 6.25 ppm, with a peak in May and a trough in October.
- The q2 forecast errors show positive lag-1 autocorrelation of approximately 0.94.

These results are obtained from the rolling-origin evaluation and are documented in the generated results files.

Atmospheric CO2 concentration measurements from one monitoring station describe changes in concentration at that location. They do not independently establish the contribution of any particular emission source.

## 4. How to Reproduce the Project

Clone the repository:

    git clone https://github.com/Kenan22w/cspc-mauna-loa-co2.git
    cd cspc-mauna-loa-co2

Create the Conda environment:

    conda env create -f environment.yml
    conda activate cspc-co2

Run the tests:

    pytest -v

Run the complete pipeline:

    snakemake --cores 1

The pipeline prepares the observations, performs the statistical analysis, runs domain checks and generates the figures.

## 5. Repository Structure

| Path | Description |
|---|---|
| data/raw/ | Original dataset |
| data/README.md | Dataset documentation |
| src/prepare.py | Data cleaning and validation |
| src/models.py | Regression, drift and Fourier models |
| src/analysis.py | Forecast evaluation and diagnostics |
| src/domain_checks.py | Scientific and domain checks |
| src/figures.py | Scientific figures |
| tests/ | Automated tests |
| Snakefile | Workflow automation |
| results/ | Generated tables, summary and figures |

## 6. Generated Outputs

| File | Description |
|---|---|
| predictions.csv | Monthly predictions from the four models |
| metrics.csv | Scores for every forecast origin |
| pooled.csv | Overall model performance |
| annual.csv | Forecast performance by year |
| coefficients.csv | Fitted model coefficients |
| spectrum.csv | Fourier amplitude spectrum |
| cycle.csv | Estimated seasonal cycle |
| grid_sensitivity.csv | Alternative forecast alignments |
| summary.json | Main scientific results |
| domain_summary.json | Atmospheric and domain checks |
| figures/record.pdf | Long-term CO2 record |
| figures/diagnostics.pdf | FFT and seasonal diagnostics |
| figures/forecast.pdf | Forecast comparisons |

## 7. Team Contributions

| Team Member | Specialty | Contribution |
|---|---|---|
| Kanan Mikayilzada | Computer Science 1 | Project coordination, data preparation and modelling |
| Tunar Avilov | Computer Science 2 | Forecast evaluation, statistical analysis and leakage testing |
| Amin Mammadzada | Computer Science 3 | Figures, Snakemake workflow and project documentation |
| Fuad Mammadli | Chemistry 1 | Domain checks and atmospheric chemistry interpretation |
| Misir Hajiyev | Chemistry 2 | Literature review, data section and seasonal interpretation |
| Nigar Orujova | Petroleum Engineering | Research introduction, discussion and scientific interpretation |


## 8. License and AI Usage

The project source code is distributed under the MIT License. See [LICENSE](LICENSE).

Dataset attribution and source information are documented in [data/README.md](data/README.md).

The use of AI tools during project development is described in the AI Usage Disclosure section of the submitted scientific paper.


# Dataset Documentation

## Dataset Source

Dataset: Carbon Dioxide Levels in Atmosphere

Source: https://www.kaggle.com/datasets/ucsandiego/carbon-dioxide

Scientific source: Scripps CO2 Program, Mauna Loa Observatory, Hawaii.

The dataset contains monthly measurements of atmospheric
carbon dioxide concentration, expressed in ppm.

## Original Data

File: data/raw/archive.csv

SHA-256:
10ca6ad5bbd137ff745cb1b86e8885bed1f57c574f6e7df82ac8f4ef87dd9135

Original rows: 720
Original columns: 7

## Data Preparation

For this project, we use only three columns:

- Year
- Month
- Carbon Dioxide (ppm)

The fitted and adjusted columns are not used because
our analysis is based on the original measurements.

Rows with missing CO2 measurements are removed.
We do not interpolate or estimate missing values.

Expected observed measurements: 703
Expected missing measurements: 17



## Scientific Source and Location

The measurements come from the Scripps CO2 Program
at Mauna Loa Observatory, Hawaii.

The observatory is located at an elevation of 3,397 metres.

Original scientific source:
https://scrippsco2.ucsd.edu/data/atmospheric-co2-data/sampling-station-records/mauna-loa-observatory-hawaii/

## Data Attribution

Credit: Scripps Institution of Oceanography
at the University of California, San Diego.

Scripps CO2 Program data and graphics are licensed
under Creative Commons Attribution 4.0 International
(CC BY 4.0).

License:
https://creativecommons.org/licenses/by/4.0/

The Kaggle dataset used in this project is available at:
https://www.kaggle.com/datasets/ucsandiego/carbon-dioxide

Note: The Kaggle listing currently displays its own
license as unknown. The Scripps attribution above
refers to the original scientific source.

## Why We Exclude Fitted Columns

We use only the original measured CO2 values.

For example, in June 1958, the original CO2 measurement
is missing, while the fitted CO2 column contains 317.22 ppm.

This fitted value is produced by a mathematical fitting
procedure, rather than being a direct measurement.

We exclude fitted and adjusted columns to avoid mixing
original observations with model-derived values.

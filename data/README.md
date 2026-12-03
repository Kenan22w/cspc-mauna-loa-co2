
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

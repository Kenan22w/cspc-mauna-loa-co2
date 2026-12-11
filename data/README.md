
# Dataset Documentation

## Dataset Source

Dataset: Carbon Dioxide Levels in Atmosphere

Kaggle source:
https://www.kaggle.com/datasets/ucsandiego/carbon-dioxide

Scientific source: Scripps CO2 Program, Scripps Institution of
Oceanography, University of California, San Diego.

The measurements were collected at Mauna Loa Observatory,
Hawaii, at an elevation of 3,397 metres.

Original scientific source:
https://scrippsco2.ucsd.edu/data/atmospheric-co2-data/sampling-station-records/mauna-loa-observatory-hawaii/

## Original Data and Integrity

File: data/raw/archive.csv

SHA-256:
10ca6ad5bbd137ff745cb1b86e8885bed1f57c574f6e7df82ac8f4ef87dd9135

Original rows: 720
Original columns: 7
Observed measurements: 703
Missing measurements: 17

The measurements represent monthly atmospheric CO2
concentrations in parts per million (ppm).

## Data Preparation

Only the following original columns are used:

- Year
- Month
- Carbon Dioxide (ppm)

Rows with missing CO2 measurements are removed.
No interpolation or estimation is performed.

The fitted and adjusted columns are excluded because
they contain processed values rather than independent
original measurements.

For example, in June 1958, the original CO2 measurement
is missing, but the fitted CO2 column contains 317.22 ppm.

Using fitted values would mix measured data with
model-derived estimates.

## Data Attribution

Credit: Scripps Institution of Oceanography,
University of California, San Diego.

The Scripps CO2 Program data and graphics are licensed
under Creative Commons Attribution 4.0 International
(CC BY 4.0).

License:
https://creativecommons.org/licenses/by/4.0/

The Kaggle listing currently identifies its own dataset
license as unknown. The attribution above refers to
the original Scripps scientific source, not a separate
license grant from Kaggle.

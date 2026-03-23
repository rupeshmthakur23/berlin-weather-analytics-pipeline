# Architecture notes

The project is organized into three operational stages:

## 1. Ingestion

`src/ingest.py` calls the Open-Meteo API and loads daily weather observations into the `raw_weather` table.

## 2. Transformation

`src/transform.py` reads from `raw_weather`, derives new analytical columns, computes rolling statistics, and writes results into `processed_weather`.

Derived fields include:

- temperature range
- month and season labels
- rolling 30-day average and standard deviation
- anomaly score and anomaly flag
- quality notes

## 3. Validation

`src/validate.py` runs post-load checks to confirm the processed layer is complete and analysis-ready.

## Tables

### raw_weather

Stores the source-aligned daily observations.

### processed_weather

Stores curated rows for analytics and dashboarding.

## Scheduling

The included GitHub Actions workflow can run the pipeline daily or on demand.

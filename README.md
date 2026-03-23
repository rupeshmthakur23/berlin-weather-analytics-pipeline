# Berlin Weather Analytics Pipeline

An end-to-end Python and PostgreSQL data pipeline that ingests daily Berlin weather data from the Open-Meteo API, stores a raw layer and a processed analytics layer, validates data quality, and can be scheduled with GitHub Actions.

![Berlin Weather Pipeline Architecture](docs/architecture.png)

## What this project demonstrates

This repository is structured like a small production-style analytics pipeline rather than a single script.

- Incremental ingestion into a `raw_weather` table
- Transformation into a `processed_weather` table with derived metrics
- Automated validation for coverage, duplicates, nulls, and quality checks
- SQL queries that can feed a BI dashboard
- Optional daily scheduling through GitHub Actions
- Local development with PostgreSQL on macOS, Linux, or Windows

## Tech stack

| Layer | Technology |
|---|---|
| Data source | Open-Meteo API |
| Language | Python 3.11 |
| Storage | PostgreSQL |
| ORM / DB | SQLAlchemy, psycopg2-binary |
| Scheduling | GitHub Actions |
| Configuration | python-dotenv |
| Analysis queries | SQL |

## Project structure

```text
weather-pipeline/
├── .github/
│   └── workflows/
│       └── daily_pipeline.yml
├── docs/
│   ├── architecture.md
│   ├── architecture.png
│   └── dashboard_preview.png
├── screenshots/
│   └── pipeline_success.png
├── sql/
│   ├── 01_create_tables.sql
│   └── 02_useful_queries.sql
├── src/
│   ├── config.py
│   ├── db.py
│   ├── ingest.py
│   ├── models.py
│   ├── transform.py
│   └── validate.py
├── tests/
│   ├── test_ingest.py
│   └── test_transform.py
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
└── run_pipeline.py
```

## Architecture

The pipeline follows a simple ELT-style flow:

1. **Ingest** weather observations from Open-Meteo.
2. **Store raw data** in PostgreSQL for traceability.
3. **Transform** raw rows into analysis-ready records.
4. **Validate** the processed table for quality and completeness.
5. **Query / visualize** the processed layer in BI tools.

See the architecture note in [`docs/architecture.md`](docs/architecture.md).

## Quick start

### 1. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Create PostgreSQL database

```bash
createdb berlin_weather
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Example `.env`:

```env
DATABASE_URL=postgresql://localhost/berlin_weather
DEBUG=false
```

### 5. Run the pipeline

```bash
PYTHONPATH=src python run_pipeline.py
```

## Example successful run

The repository includes a run screenshot captured from a successful local execution:

![Successful local run](screenshots/pipeline_success.png)

Example validation outcome from the local run:

- Processed records written: `729`
- Total records present after validation: `730`
- Data coverage: `730 / 730 expected days`
- Validation result: `PASSED`

## Dashboard / reporting layer

This repository does not ship a live hosted dashboard URL. Instead, it includes SQL queries and a dashboard-ready processed table that can be connected to tools such as Looker Studio, Metabase, Power BI, or Tableau.

Illustrative dashboard layout:

![Dashboard Preview](docs/dashboard_preview.png)

Suggested dashboard views:

- Daily mean temperature trend
- Daily precipitation totals
- Monthly average temperature
- Temperature anomaly counts over time

## Automation with GitHub Actions

A workflow is included at `.github/workflows/daily_pipeline.yml`.

To use it in your own repository:

1. Push this project to GitHub.
2. Go to **Settings → Secrets and variables → Actions**.
3. Add a repository secret named `DATABASE_URL`.
4. Trigger the workflow manually or let the schedule run automatically.

## Data quality checks

Validation includes:

- no duplicate dates in `processed_weather`
- no null temperatures in recent processed data
- date freshness checks
- quality-check pass rate reporting
- anomaly summaries for recent dates
- expected day coverage across the date range

## Useful SQL

Useful starter queries are included in [`sql/02_useful_queries.sql`](sql/02_useful_queries.sql), including:

- record counts
- date coverage
- anomaly inspection
- monthly trend summaries

## Notes on the implementation

This repo includes a fix for SQLAlchemy detached-session issues in the transformation step by copying ORM rows into plain Python structures before the session closes. That makes the project more stable for local PostgreSQL execution on macOS.

## Future improvements

- reduce anomaly over-flagging by using seasonal baselines instead of only rolling windows
- batch database writes for faster backfills
- add a real BI dashboard export or hosted dashboard link
- add CI test execution on pull requests

## Author

Rupesh Thakur
# berlin-weather-analytics-pipeline

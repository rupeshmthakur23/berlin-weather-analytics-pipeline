"""
ingest.py
Pulls weather data from Open-Meteo API and stores it in the raw_weather table.

Open-Meteo is completely free and requires no API key.
Archive endpoint: https://archive-api.open-meteo.com/v1/archive
Forecast endpoint: https://api.open-meteo.com/v1/forecast

This module handles:
- First-run backfill (pulls 2 years of history)
- Daily incremental updates (pulls only what is missing)
- Idempotent upserts (safe to run multiple times)
"""

import logging
import requests
from datetime import date, datetime, timedelta
from typing import Optional

from config import (
    CITY_NAME, LATITUDE, LONGITUDE, TIMEZONE,
    OPEN_METEO_ARCHIVE_URL, OPEN_METEO_BASE_URL,
    DAILY_VARIABLES, BACKFILL_YEARS
)
from db import get_db, get_latest_raw_date, upsert_raw, check_connection
from models import RawWeather

logger = logging.getLogger(__name__)


# ─── API client ───────────────────────────────────────────────────────────────

def fetch_weather_from_api(start_date: date, end_date: date) -> dict:
    """
    Fetches daily weather data from Open-Meteo for a date range.

    Uses the archive endpoint for historical data (anything before today).
    Falls back to the forecast endpoint for today and near-future.

    Returns raw JSON response from the API.
    Raises requests.HTTPError if the API returns an error.
    """
    today = date.today()

    # Use archive endpoint for historical data
    if end_date < today:
        url = OPEN_METEO_ARCHIVE_URL
    else:
        url = OPEN_METEO_BASE_URL

    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "daily": ",".join(DAILY_VARIABLES),
        "timezone": TIMEZONE,
    }

    logger.info(f"Fetching weather data: {start_date} to {end_date} from {url}")

    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()

    data = response.json()
    logger.info(f"API returned {len(data.get('daily', {}).get('time', []))} days of data")
    return data


def parse_api_response(api_data: dict) -> list[RawWeather]:
    """
    Converts the raw API JSON response into a list of RawWeather objects.

    The Open-Meteo API returns data as arrays — one value per day.
    We zip them together to get one dict per day, then build model objects.
    """
    daily = api_data.get("daily", {})
    dates = daily.get("time", [])

    if not dates:
        logger.warning("API response contained no daily data")
        return []

    records = []
    for i, date_str in enumerate(dates):
        def safe_get(key, idx=i):
            values = daily.get(key, [])
            if idx < len(values):
                return values[idx]
            return None

        record = RawWeather(
            date=date.fromisoformat(date_str),
            city=CITY_NAME,
            latitude=api_data.get("latitude"),
            longitude=api_data.get("longitude"),
            temperature_max=safe_get("temperature_2m_max"),
            temperature_min=safe_get("temperature_2m_min"),
            temperature_mean=safe_get("temperature_2m_mean"),
            apparent_temperature_max=safe_get("apparent_temperature_max"),
            apparent_temperature_min=safe_get("apparent_temperature_min"),
            precipitation_sum=safe_get("precipitation_sum"),
            rain_sum=safe_get("rain_sum"),
            snowfall_sum=safe_get("snowfall_sum"),
            precipitation_hours=safe_get("precipitation_hours"),
            wind_speed_max=safe_get("wind_speed_10m_max"),
            wind_gusts_max=safe_get("wind_gusts_10m_max"),
            wind_direction_dominant=safe_get("wind_direction_10m_dominant"),
            shortwave_radiation_sum=safe_get("shortwave_radiation_sum"),
            ingested_at=datetime.utcnow(),
            api_source=OPEN_METEO_ARCHIVE_URL,
        )
        records.append(record)

    return records


# ─── Ingestion logic ──────────────────────────────────────────────────────────

def determine_date_range() -> tuple[date, date]:
    """
    Works out which date range to fetch.

    - If raw_weather is empty: backfill BACKFILL_YEARS years of history
    - If raw_weather has data: fetch from the day after the latest record to yesterday
    """
    today = date.today()
    yesterday = today - timedelta(days=1)

    with get_db() as db:
        latest_date = get_latest_raw_date(db)

    if latest_date is None:
        # First run — backfill from N years ago
        start_date = date(today.year - BACKFILL_YEARS, today.month, today.day)
        logger.info(f"No existing data found. Running backfill from {start_date}")
    else:
        # Incremental — start from the day after what we already have
        start_date = latest_date + timedelta(days=1)
        logger.info(f"Existing data found up to {latest_date}. Fetching from {start_date}")

    if start_date > yesterday:
        logger.info("Data is already up to date. Nothing to fetch.")
        return None, None

    return start_date, yesterday


def run_ingestion(start_date: Optional[date] = None, end_date: Optional[date] = None) -> int:
    """
    Main ingestion function. Fetches data and writes to raw_weather.

    Args:
        start_date: override start date (default: auto-determined)
        end_date: override end date (default: yesterday)

    Returns:
        Number of records successfully written
    """
    logger.info("=== Starting ingestion ===")

    # Check database is reachable
    check_connection()

    # Determine what to fetch
    if start_date is None or end_date is None:
        start_date, end_date = determine_date_range()

    if start_date is None:
        logger.info("Nothing to ingest. Exiting.")
        return 0

    # Open-Meteo has a max range per request — split into 1-year chunks if needed
    records_written = 0
    current_start = start_date

    while current_start <= end_date:
        # Process up to 365 days at a time
        chunk_end = min(current_start + timedelta(days=364), end_date)

        try:
            # Fetch from API
            api_data = fetch_weather_from_api(current_start, chunk_end)
            records = parse_api_response(api_data)

            if not records:
                logger.warning(f"No records returned for {current_start} to {chunk_end}")
                current_start = chunk_end + timedelta(days=1)
                continue

            # Write to database
            with get_db() as db:
                for record in records:
                    upsert_raw(db, record)
                    records_written += 1

            logger.info(f"Wrote {len(records)} records for {current_start} to {chunk_end}")

        except requests.HTTPError as e:
            logger.error(f"API error for {current_start} to {chunk_end}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise

        current_start = chunk_end + timedelta(days=1)

    logger.info(f"=== Ingestion complete. {records_written} records written. ===")
    return records_written


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )
    run_ingestion()

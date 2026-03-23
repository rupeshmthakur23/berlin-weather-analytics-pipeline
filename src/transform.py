"""
transform.py
Transforms raw_weather records into the processed_weather table.

This layer:
- Derives new columns (temperature range, season, anomaly scores)
- Applies data quality checks
- Calculates rolling statistics for anomaly detection
- Writes clean, analysis-ready records to processed_weather
"""

import logging
from datetime import date, datetime, timedelta
from typing import Optional

from config import (
    TEMP_MIN_VALID,
    TEMP_MAX_VALID,
    PRECIP_MIN_VALID,
    PRECIP_MAX_VALID,
    ANOMALY_STD_THRESHOLD,
    ROLLING_WINDOW_DAYS,
    CITY_NAME,
)
from db import (
    get_db,
    get_latest_raw_date,
    get_latest_processed_date,
    get_raw_records_for_processing,
    get_processed_for_rolling_calc,
    upsert_processed,
)
from models import RawWeather, ProcessedWeather

logger = logging.getLogger(__name__)


def get_season(month: int) -> str:
    """Returns the meteorological season for a given month number."""
    if month in (12, 1, 2):
        return "Winter"
    if month in (3, 4, 5):
        return "Spring"
    if month in (6, 7, 8):
        return "Summer"
    return "Autumn"


def get_month_name(month: int) -> str:
    """Returns full month name from month number."""
    months = {
        1: "January",
        2: "February",
        3: "March",
        4: "April",
        5: "May",
        6: "June",
        7: "July",
        8: "August",
        9: "September",
        10: "October",
        11: "November",
        12: "December",
    }
    return months.get(month, "Unknown")


def check_quality(raw: RawWeather) -> tuple[bool, str]:
    """
    Runs data quality checks on a raw record.

    Returns:
        (passed: bool, notes: str) — True if all checks pass
    """
    issues = []

    if raw.temperature_mean is None:
        issues.append("temperature_mean is null")
    if raw.date is None:
        issues.append("date is null")

    if raw.temperature_mean is not None:
        if raw.temperature_mean < TEMP_MIN_VALID:
            issues.append(
                f"temperature_mean {raw.temperature_mean} below minimum {TEMP_MIN_VALID}"
            )
        if raw.temperature_mean > TEMP_MAX_VALID:
            issues.append(
                f"temperature_mean {raw.temperature_mean} above maximum {TEMP_MAX_VALID}"
            )

    if raw.date and raw.date > date.today():
        issues.append(f"date {raw.date} is in the future")

    if raw.precipitation_sum is not None:
        if raw.precipitation_sum < PRECIP_MIN_VALID:
            issues.append(f"precipitation {raw.precipitation_sum} is negative")
        if raw.precipitation_sum > PRECIP_MAX_VALID:
            issues.append(
                f"precipitation {raw.precipitation_sum} exceeds maximum {PRECIP_MAX_VALID}"
            )

    passed = len(issues) == 0
    notes = "; ".join(issues) if issues else "all checks passed"
    return passed, notes


def calculate_rolling_stats(
    existing_processed: list[dict],
    current_date: date,
) -> tuple[Optional[float], Optional[float]]:
    """
    Calculates the rolling mean and std of temperature_mean
    for anomaly detection.

    existing_processed must be a list of plain dicts:
    [{"date": ..., "temperature_mean": ...}, ...]

    Returns (rolling_avg, rolling_std) or (None, None) if insufficient data.
    """
    if not existing_processed:
        return None, None

    temps = []
    for record in existing_processed:
        record_temp = record.get("temperature_mean")
        record_date = record.get("date")

        if record_temp is not None and record_date is not None and record_date < current_date:
            temps.append(record_temp)

    if len(temps) < 7:
        return None, None

    recent_temps = temps[-ROLLING_WINDOW_DAYS:]
    rolling_avg = sum(recent_temps) / len(recent_temps)

    if len(recent_temps) < 2:
        return rolling_avg, None

    variance = sum((t - rolling_avg) ** 2 for t in recent_temps) / (len(recent_temps) - 1)
    rolling_std = variance ** 0.5

    return rolling_avg, rolling_std


def transform_record(
    raw: RawWeather,
    rolling_avg: Optional[float],
    rolling_std: Optional[float],
) -> ProcessedWeather:
    """
    Converts a single RawWeather record into a ProcessedWeather record.
    All derived columns are calculated here.
    """
    passed_qc, quality_notes = check_quality(raw)

    temp_range = None
    if raw.temperature_max is not None and raw.temperature_min is not None:
        temp_range = round(raw.temperature_max - raw.temperature_min, 2)

    apparent_mean = None
    if raw.apparent_temperature_max is not None and raw.apparent_temperature_min is not None:
        apparent_mean = round(
            (raw.apparent_temperature_max + raw.apparent_temperature_min) / 2, 2
        )

    anomaly_score = None
    is_anomaly = False
    if (
        rolling_avg is not None
        and rolling_std is not None
        and rolling_std > 0
        and raw.temperature_mean is not None
    ):
        anomaly_score = round((raw.temperature_mean - rolling_avg) / rolling_std, 3)
        is_anomaly = abs(anomaly_score) > ANOMALY_STD_THRESHOLD

    record_date = raw.date
    year = record_date.year
    month = record_date.month
    day_of_year = record_date.timetuple().tm_yday

    return ProcessedWeather(
        date=record_date,
        city=raw.city or CITY_NAME,
        temperature_max=raw.temperature_max,
        temperature_min=raw.temperature_min,
        temperature_mean=raw.temperature_mean,
        temperature_range=temp_range,
        apparent_temperature_max=raw.apparent_temperature_max,
        apparent_temperature_min=raw.apparent_temperature_min,
        apparent_temperature_mean=apparent_mean,
        precipitation_sum=raw.precipitation_sum,
        rain_sum=raw.rain_sum,
        snowfall_sum=raw.snowfall_sum,
        is_rainy_day=(raw.precipitation_sum or 0) >= 1.0,
        is_snowy_day=(raw.snowfall_sum or 0) > 0.0,
        wind_speed_max=raw.wind_speed_max,
        wind_gusts_max=raw.wind_gusts_max,
        shortwave_radiation_sum=raw.shortwave_radiation_sum,
        year=year,
        month=month,
        day_of_year=day_of_year,
        season=get_season(month),
        month_name=get_month_name(month),
        rolling_avg_30d=round(rolling_avg, 2) if rolling_avg is not None else None,
        rolling_std_30d=round(rolling_std, 2) if rolling_std is not None else None,
        temp_anomaly_score=anomaly_score,
        is_temperature_anomaly=is_anomaly,
        passed_quality_check=passed_qc,
        quality_notes=quality_notes,
        processed_at=datetime.utcnow(),
        raw_weather_date=record_date,
    )


def _raw_record_to_dict(raw: RawWeather) -> dict:
    """Copy ORM raw record fields into a plain dict."""
    return {
        "date": raw.date,
        "city": raw.city,
        "temperature_max": raw.temperature_max,
        "temperature_min": raw.temperature_min,
        "temperature_mean": raw.temperature_mean,
        "apparent_temperature_max": raw.apparent_temperature_max,
        "apparent_temperature_min": raw.apparent_temperature_min,
        "precipitation_sum": raw.precipitation_sum,
        "rain_sum": raw.rain_sum,
        "snowfall_sum": raw.snowfall_sum,
        "wind_speed_max": raw.wind_speed_max,
        "wind_gusts_max": raw.wind_gusts_max,
        "shortwave_radiation_sum": raw.shortwave_radiation_sum,
    }


def _processed_record_to_dict(record: ProcessedWeather) -> dict:
    """Copy ORM processed record fields into a plain dict."""
    return {
        "date": record.date,
        "temperature_mean": record.temperature_mean,
    }


def run_transformation(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> int:
    """
    Main transformation function. Reads from raw_weather, writes to processed_weather.

    Args:
        start_date: override start date (default: day after latest processed record)
        end_date: override end date (default: latest raw record)

    Returns:
        Number of records processed
    """
    logger.info("=== Starting transformation ===")

    with get_db() as db:
        latest_raw = get_latest_raw_date(db)
        latest_processed = get_latest_processed_date(db)

    if latest_raw is None:
        logger.warning("No raw data found. Run ingestion first.")
        return 0

    if start_date is None:
        start_date = (
            latest_processed + timedelta(days=1)
            if latest_processed is not None
            else date(date.today().year - 2, 1, 1)
        )

    if end_date is None:
        end_date = latest_raw

    if start_date > end_date:
        logger.info("Processed data is already up to date. Nothing to transform.")
        return 0

    logger.info(f"Transforming records from {start_date} to {end_date}")

    with get_db() as db:
        raw_records = get_raw_records_for_processing(db, start_date, end_date)

        if not raw_records:
            logger.warning("No raw records found in the specified date range.")
            return 0

        logger.info(f"Found {len(raw_records)} raw records to transform")
        raw_data = [_raw_record_to_dict(raw) for raw in raw_records]

    records_processed = 0

    for raw_dict in raw_data:
        raw = RawWeather(**raw_dict)

        with get_db() as db:
            recent_processed_records = get_processed_for_rolling_calc(
                db,
                end_date=raw.date - timedelta(days=1),
                window_days=ROLLING_WINDOW_DAYS + 10,
            )
            recent_processed = [
                _processed_record_to_dict(record)
                for record in recent_processed_records
            ]

        rolling_avg, rolling_std = calculate_rolling_stats(recent_processed, raw.date)
        processed = transform_record(raw, rolling_avg, rolling_std)

        with get_db() as db:
            upsert_processed(db, processed)

        records_processed += 1

        if records_processed % 100 == 0:
            logger.info(f"  ... processed {records_processed} records")

    logger.info(f"=== Transformation complete. {records_processed} records processed. ===")
    logger.info(f"Transformation covered {records_processed} records.")

    return records_processed


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    run_transformation()

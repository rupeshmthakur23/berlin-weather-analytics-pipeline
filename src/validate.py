"""
validate.py
Post-run data quality report.

Runs after transformation to check the processed_weather table
and report on data completeness, quality, and anomalies.
Exits with code 1 if critical checks fail — this causes GitHub Actions
to mark the pipeline run as failed.
"""

import logging
import sys
from datetime import date, timedelta

from sqlalchemy import text
from db import engine

logger = logging.getLogger(__name__)


def run_validation() -> bool:
    """
    Runs a suite of data quality checks on the processed_weather table.

    Returns True if all critical checks pass, False otherwise.
    Logs warnings for non-critical issues.
    """
    logger.info("=== Starting validation ===")
    critical_failures = []
    warnings = []

    with engine.connect() as conn:

        # ── Check 1: Table has data ───────────────────────────────────────────
        count = conn.execute(
            text("SELECT COUNT(*) FROM processed_weather")
        ).scalar()

        if count == 0:
            critical_failures.append("processed_weather table is empty")
        else:
            logger.info(f"✓ processed_weather has {count:,} records")

        # ── Check 2: Recent data exists ───────────────────────────────────────
        latest_date = conn.execute(
            text("SELECT MAX(date) FROM processed_weather")
        ).scalar()

        if latest_date is None:
            critical_failures.append("No dates found in processed_weather")
        else:
            days_behind = (date.today() - latest_date).days
            if days_behind > 3:
                warnings.append(
                    f"Latest processed record is {days_behind} days old ({latest_date}). "
                    f"Expected within 1-2 days."
                )
            else:
                logger.info(f"✓ Latest record: {latest_date} ({days_behind} days ago)")

        # ── Check 3: No null temperatures in recent data ──────────────────────
        null_temps = conn.execute(
            text("""
                SELECT COUNT(*) FROM processed_weather
                WHERE temperature_mean IS NULL
                AND date >= CURRENT_DATE - INTERVAL '30 days'
            """)
        ).scalar()

        if null_temps > 0:
            warnings.append(f"{null_temps} records in last 30 days have null temperature_mean")
        else:
            logger.info("✓ No null temperatures in recent data")

        # ── Check 4: No duplicate dates ───────────────────────────────────────
        duplicates = conn.execute(
            text("""
                SELECT COUNT(*) FROM (
                    SELECT date, COUNT(*) as cnt
                    FROM processed_weather
                    GROUP BY date
                    HAVING COUNT(*) > 1
                ) dupes
            """)
        ).scalar()

        if duplicates > 0:
            critical_failures.append(
                f"{duplicates} dates have duplicate records in processed_weather"
            )
        else:
            logger.info("✓ No duplicate dates")

        # ── Check 5: Quality check pass rate ──────────────────────────────────
        failed_qc = conn.execute(
            text("""
                SELECT COUNT(*) FROM processed_weather
                WHERE passed_quality_check = false
            """)
        ).scalar()

        if count > 0:
            fail_rate = (failed_qc / count) * 100
            if fail_rate > 5:
                warnings.append(
                    f"{failed_qc} records failed quality checks ({fail_rate:.1f}%). "
                    f"Check quality_notes column for details."
                )
            else:
                logger.info(
                    f"✓ Quality check pass rate: {100 - fail_rate:.1f}% "
                    f"({failed_qc} failed)"
                )

        # ── Check 6: Anomaly summary ──────────────────────────────────────────
        anomaly_count = conn.execute(
            text("""
                SELECT COUNT(*) FROM processed_weather
                WHERE is_temperature_anomaly = true
            """)
        ).scalar()

        logger.info(f"ℹ Temperature anomalies detected total: {anomaly_count}")

        # Recent anomalies
        recent_anomalies = conn.execute(
            text("""
                SELECT date, temperature_mean, temp_anomaly_score
                FROM processed_weather
                WHERE is_temperature_anomaly = true
                AND date >= CURRENT_DATE - INTERVAL '30 days'
                ORDER BY date DESC
            """)
        ).fetchall()

        if recent_anomalies:
            logger.info(f"ℹ Recent anomalies (last 30 days):")
            for row in recent_anomalies:
                logger.info(
                    f"  {row[0]}: {row[1]:.1f}°C "
                    f"(anomaly score: {row[2]:.2f})"
                )

        # ── Check 7: Data coverage ────────────────────────────────────────────
        earliest_date = conn.execute(
            text("SELECT MIN(date) FROM processed_weather")
        ).scalar()

        if earliest_date and latest_date:
            expected_days = (latest_date - earliest_date).days + 1
            coverage = (count / expected_days) * 100 if expected_days > 0 else 0
            logger.info(
                f"ℹ Data coverage: {count:,} of {expected_days:,} expected days "
                f"({coverage:.1f}%) from {earliest_date} to {latest_date}"
            )
            if coverage < 95:
                warnings.append(
                    f"Data coverage is only {coverage:.1f}%. "
                    f"Some dates may be missing."
                )

    # ── Summary ───────────────────────────────────────────────────────────────
    logger.info("\n=== Validation Summary ===")

    if warnings:
        for w in warnings:
            logger.warning(f"⚠ WARNING: {w}")

    if critical_failures:
        for f in critical_failures:
            logger.error(f"✗ CRITICAL: {f}")
        logger.error(f"Validation FAILED with {len(critical_failures)} critical issue(s)")
        return False

    logger.info(
        f"✓ Validation PASSED "
        f"({len(warnings)} warning(s), 0 critical failures)"
    )
    return True


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )
    passed = run_validation()
    sys.exit(0 if passed else 1)

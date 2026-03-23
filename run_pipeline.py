"""
run_pipeline.py
Main entry point for the weather pipeline.

Run this manually or let GitHub Actions call it automatically.

Usage:
    python run_pipeline.py                  # normal daily run
    python run_pipeline.py --backfill       # force re-pull from scratch
    python run_pipeline.py --validate-only  # just run validation
"""

import logging
import sys
import argparse
from datetime import date, timedelta

# Set up logging before importing anything else
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ]
)

logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Berlin Weather Analytics Pipeline")
    parser.add_argument(
        "--backfill",
        action="store_true",
        help="Force re-ingestion from scratch (clears raw and processed tables)"
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Skip ingestion and transformation, just run validation"
    )
    parser.add_argument(
        "--start-date",
        type=str,
        help="Override start date (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--end-date",
        type=str,
        help="Override end date (YYYY-MM-DD)"
    )
    args = parser.parse_args()

    start_date = date.fromisoformat(args.start_date) if args.start_date else None
    end_date = date.fromisoformat(args.end_date) if args.end_date else None

    logger.info("=" * 60)
    logger.info("Berlin Weather Analytics Pipeline")
    logger.info(f"Run date: {date.today()}")
    logger.info("=" * 60)

    # Import here so logging is set up first
    from db import create_tables, check_connection
    from ingest import run_ingestion
    from transform import run_transformation
    from validate import run_validation

    try:
        # Step 0: Ensure tables exist
        create_tables()

        if args.validate_only:
            logger.info("Running validation only (skipping ingestion and transformation)")
            passed = run_validation()
            sys.exit(0 if passed else 1)

        if args.backfill:
            logger.warning(
                "Backfill mode enabled. This will re-ingest from scratch. "
                "Existing data will be overwritten."
            )
            # On backfill, let determine_date_range handle it naturally
            # by passing start_date=None which triggers the backfill logic

        # Step 1: Ingest raw data
        records_ingested = run_ingestion(
            start_date=start_date,
            end_date=end_date
        )
        logger.info(f"Ingestion: {records_ingested} records written to raw_weather")

        # Step 2: Transform to processed layer
        records_transformed = run_transformation(
            start_date=start_date,
            end_date=end_date
        )
        logger.info(f"Transformation: {records_transformed} records written to processed_weather")

        # Step 3: Validate
        passed = run_validation()

        if not passed:
            logger.error("Pipeline completed but validation FAILED.")
            sys.exit(1)

        logger.info("=" * 60)
        logger.info("Pipeline completed successfully.")
        logger.info(f"  Records ingested:   {records_ingested}")
        logger.info(f"  Records processed:  {records_transformed}")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"Pipeline failed with error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

"""
db.py
Database connection management and helper functions.
All database interaction goes through this module.
"""

import logging
from contextlib import contextmanager
from datetime import date

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session

from config import DATABASE_URL, DEBUG
from models import Base

logger = logging.getLogger(__name__)

engine = create_engine(
    DATABASE_URL,
    echo=DEBUG,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


@contextmanager
def get_db() -> Session:
    """
    Provides a transactional database session.
    Automatically commits on success, rolls back on error.
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception as e:
        db.rollback()
        logger.error(f"Database error, rolling back: {e}")
        raise
    finally:
        db.close()


def create_tables():
    """Creates all tables if they do not exist. Safe to run multiple times."""
    logger.info("Creating database tables if they don't exist...")
    Base.metadata.create_all(bind=engine)
    logger.info("Tables ready.")


def check_connection():
    """Verifies the database is reachable. Raises on failure."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Database connection OK")
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        raise


def get_latest_raw_date(db: Session) -> date | None:
    result = db.execute(text("SELECT MAX(date) FROM raw_weather")).scalar()
    return result


def get_latest_processed_date(db: Session) -> date | None:
    result = db.execute(text("SELECT MAX(date) FROM processed_weather")).scalar()
    return result


def raw_date_exists(db: Session, check_date: date) -> bool:
    result = db.execute(
        text("SELECT COUNT(*) FROM raw_weather WHERE date = :d"),
        {"d": check_date},
    ).scalar()
    return result > 0


def processed_date_exists(db: Session, check_date: date) -> bool:
    result = db.execute(
        text("SELECT COUNT(*) FROM processed_weather WHERE date = :d"),
        {"d": check_date},
    ).scalar()
    return result > 0


def get_raw_records_for_processing(db: Session, start_date: date, end_date: date):
    from models import RawWeather
    return (
        db.query(RawWeather)
        .filter(RawWeather.date >= start_date, RawWeather.date <= end_date)
        .order_by(RawWeather.date)
        .all()
    )


def get_processed_for_rolling_calc(db: Session, end_date: date, window_days: int = 60):
    from models import ProcessedWeather
    return (
        db.query(ProcessedWeather)
        .filter(ProcessedWeather.date <= end_date)
        .order_by(ProcessedWeather.date)
        .limit(window_days * 2)
        .all()
    )


def upsert_raw(db: Session, record) -> None:
    from models import RawWeather
    existing = db.query(RawWeather).filter(RawWeather.date == record.date).first()
    if existing:
        db.delete(existing)
        db.flush()
    db.add(record)


def upsert_processed(db: Session, record) -> None:
    from models import ProcessedWeather
    existing = db.query(ProcessedWeather).filter(
        ProcessedWeather.date == record.date
    ).first()
    if existing:
        db.delete(existing)
        db.flush()
    db.add(record)

"""
models.py
SQLAlchemy table definitions for both raw and processed layers.

Two-layer architecture:
- raw_weather: exactly what came from the API, nothing changed
- processed_weather: cleaned, validated, with derived columns added
"""

from sqlalchemy import (
    Column, Integer, Float, String, Date, DateTime,
    Boolean, MetaData, Table, text
)
from sqlalchemy.orm import DeclarativeBase
from datetime import datetime


class Base(DeclarativeBase):
    pass


class RawWeather(Base):
    """
    Raw layer — stores API response exactly as received.
    Nothing is changed or calculated here.
    If we ever need to reprocess, we can always go back to this.
    """
    __tablename__ = "raw_weather"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, unique=True, index=True)
    city = Column(String(100), nullable=False)
    latitude = Column(Float)
    longitude = Column(Float)

    # Temperature (°C)
    temperature_max = Column(Float)
    temperature_min = Column(Float)
    temperature_mean = Column(Float)
    apparent_temperature_max = Column(Float)
    apparent_temperature_min = Column(Float)

    # Precipitation (mm)
    precipitation_sum = Column(Float)
    rain_sum = Column(Float)
    snowfall_sum = Column(Float)
    precipitation_hours = Column(Float)

    # Wind
    wind_speed_max = Column(Float)       # km/h
    wind_gusts_max = Column(Float)       # km/h
    wind_direction_dominant = Column(Float)  # degrees

    # Solar radiation
    shortwave_radiation_sum = Column(Float)  # MJ/m²

    # Metadata
    ingested_at = Column(DateTime, default=datetime.utcnow)
    api_source = Column(String(200))

    def __repr__(self):
        return f"<RawWeather date={self.date} city={self.city}>"


class ProcessedWeather(Base):
    """
    Processed layer — cleaned, validated, with derived columns.
    This is what the dashboard reads from.
    """
    __tablename__ = "processed_weather"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, unique=True, index=True)
    city = Column(String(100), nullable=False)

    # Core temperature metrics (°C)
    temperature_max = Column(Float)
    temperature_min = Column(Float)
    temperature_mean = Column(Float)
    temperature_range = Column(Float)        # derived: max - min

    # Feels-like temperature (°C)
    apparent_temperature_max = Column(Float)
    apparent_temperature_min = Column(Float)
    apparent_temperature_mean = Column(Float)  # derived: avg of max and min

    # Precipitation (mm)
    precipitation_sum = Column(Float)
    rain_sum = Column(Float)
    snowfall_sum = Column(Float)
    is_rainy_day = Column(Boolean)           # derived: precipitation > 1mm
    is_snowy_day = Column(Boolean)           # derived: snowfall > 0mm

    # Wind (km/h)
    wind_speed_max = Column(Float)
    wind_gusts_max = Column(Float)

    # Solar radiation (MJ/m²)
    shortwave_radiation_sum = Column(Float)

    # Derived time features
    year = Column(Integer)                   # derived from date
    month = Column(Integer)
    day_of_year = Column(Integer)
    season = Column(String(20))              # derived: Spring/Summer/Autumn/Winter
    month_name = Column(String(20))

    # Anomaly detection
    rolling_avg_30d = Column(Float)          # 30-day rolling mean of temp_mean
    rolling_std_30d = Column(Float)          # 30-day rolling std of temp_mean
    temp_anomaly_score = Column(Float)       # (temp_mean - rolling_avg) / rolling_std
    is_temperature_anomaly = Column(Boolean) # True if |anomaly_score| > 2.0

    # Data quality
    passed_quality_check = Column(Boolean, default=True)
    quality_notes = Column(String(500))

    # Metadata
    processed_at = Column(DateTime, default=datetime.utcnow)
    raw_weather_date = Column(Date)          # links back to raw table

    def __repr__(self):
        return f"<ProcessedWeather date={self.date} temp={self.temperature_mean}°C>"

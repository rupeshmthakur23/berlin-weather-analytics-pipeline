"""
config.py
All configuration and constants in one place.
Change values here — nothing else needs to be touched.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ─── Database ────────────────────────────────────────────────────────────────
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://localhost/berlin_weather")
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

# ─── Location ────────────────────────────────────────────────────────────────
CITY_NAME = "Berlin"
LATITUDE = 52.5200
LONGITUDE = 13.4050
TIMEZONE = "Europe/Berlin"

# ─── API ─────────────────────────────────────────────────────────────────────
# Open-Meteo is completely free — no API key required
OPEN_METEO_BASE_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

# Weather variables to pull from the API
DAILY_VARIABLES = [
    "temperature_2m_max",
    "temperature_2m_min",
    "temperature_2m_mean",
    "apparent_temperature_max",
    "apparent_temperature_min",
    "precipitation_sum",
    "rain_sum",
    "snowfall_sum",
    "precipitation_hours",
    "wind_speed_10m_max",
    "wind_gusts_10m_max",
    "wind_direction_10m_dominant",
    "shortwave_radiation_sum",
]

# ─── Historical backfill ─────────────────────────────────────────────────────
# How many years of history to pull on first run
BACKFILL_YEARS = 2

# ─── Data quality thresholds ─────────────────────────────────────────────────
# Realistic min/max for Berlin
TEMP_MIN_VALID = -35.0   # °C — coldest ever recorded in Germany region
TEMP_MAX_VALID = 45.0    # °C — well above hottest ever recorded
PRECIP_MIN_VALID = 0.0   # mm — can't be negative
PRECIP_MAX_VALID = 200.0 # mm — extreme but possible daily max

# Anomaly detection: flag if > N standard deviations from 30-day rolling mean
ANOMALY_STD_THRESHOLD = 2.0
ROLLING_WINDOW_DAYS = 30

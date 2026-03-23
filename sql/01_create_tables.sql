-- 01_create_tables.sql
-- Run this once to set up the database schema.
-- Safe to run multiple times (uses IF NOT EXISTS).

-- Raw weather table — stores API data exactly as received
CREATE TABLE IF NOT EXISTS raw_weather (
    id                       SERIAL PRIMARY KEY,
    date                     DATE NOT NULL UNIQUE,
    city                     VARCHAR(100) NOT NULL,
    latitude                 FLOAT,
    longitude                FLOAT,
    temperature_max          FLOAT,
    temperature_min          FLOAT,
    temperature_mean         FLOAT,
    apparent_temperature_max FLOAT,
    apparent_temperature_min FLOAT,
    precipitation_sum        FLOAT,
    rain_sum                 FLOAT,
    snowfall_sum             FLOAT,
    precipitation_hours      FLOAT,
    wind_speed_max           FLOAT,
    wind_gusts_max           FLOAT,
    wind_direction_dominant  FLOAT,
    shortwave_radiation_sum  FLOAT,
    ingested_at              TIMESTAMP DEFAULT NOW(),
    api_source               VARCHAR(200)
);

CREATE INDEX IF NOT EXISTS idx_raw_weather_date ON raw_weather(date);

-- Processed weather table — cleaned and enriched for analysis
CREATE TABLE IF NOT EXISTS processed_weather (
    id                          SERIAL PRIMARY KEY,
    date                        DATE NOT NULL UNIQUE,
    city                        VARCHAR(100) NOT NULL,
    temperature_max             FLOAT,
    temperature_min             FLOAT,
    temperature_mean            FLOAT,
    temperature_range           FLOAT,
    apparent_temperature_max    FLOAT,
    apparent_temperature_min    FLOAT,
    apparent_temperature_mean   FLOAT,
    precipitation_sum           FLOAT,
    rain_sum                    FLOAT,
    snowfall_sum                FLOAT,
    is_rainy_day                BOOLEAN,
    is_snowy_day                BOOLEAN,
    wind_speed_max              FLOAT,
    wind_gusts_max              FLOAT,
    shortwave_radiation_sum     FLOAT,
    year                        INTEGER,
    month                       INTEGER,
    day_of_year                 INTEGER,
    season                      VARCHAR(20),
    month_name                  VARCHAR(20),
    rolling_avg_30d             FLOAT,
    rolling_std_30d             FLOAT,
    temp_anomaly_score          FLOAT,
    is_temperature_anomaly      BOOLEAN DEFAULT FALSE,
    passed_quality_check        BOOLEAN DEFAULT TRUE,
    quality_notes               VARCHAR(500),
    processed_at                TIMESTAMP DEFAULT NOW(),
    raw_weather_date            DATE
);

CREATE INDEX IF NOT EXISTS idx_processed_weather_date   ON processed_weather(date);
CREATE INDEX IF NOT EXISTS idx_processed_weather_year   ON processed_weather(year);
CREATE INDEX IF NOT EXISTS idx_processed_weather_season ON processed_weather(season);
CREATE INDEX IF NOT EXISTS idx_processed_anomaly        ON processed_weather(is_temperature_anomaly);

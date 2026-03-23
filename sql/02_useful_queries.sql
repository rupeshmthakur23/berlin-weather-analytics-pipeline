-- 02_useful_queries.sql
-- Analysis queries — use these in Looker Studio or for ad-hoc exploration.

-- ─── 1. Monthly temperature summary ─────────────────────────────────────────
-- Shows average, min, max temperature per month with year-over-year comparison
SELECT
    year,
    month,
    month_name,
    ROUND(AVG(temperature_mean)::numeric, 1) AS avg_temp,
    ROUND(MIN(temperature_min)::numeric, 1)  AS min_temp,
    ROUND(MAX(temperature_max)::numeric, 1)  AS max_temp,
    ROUND(SUM(precipitation_sum)::numeric, 1) AS total_precip_mm,
    COUNT(*) FILTER (WHERE is_rainy_day) AS rainy_days,
    COUNT(*) FILTER (WHERE is_snowy_day) AS snowy_days,
    COUNT(*) AS total_days
FROM processed_weather
GROUP BY year, month, month_name
ORDER BY year, month;


-- ─── 2. Seasonal averages ────────────────────────────────────────────────────
SELECT
    year,
    season,
    ROUND(AVG(temperature_mean)::numeric, 1) AS avg_temp,
    ROUND(SUM(precipitation_sum)::numeric, 1) AS total_precip_mm,
    COUNT(*) FILTER (WHERE is_rainy_day) AS rainy_days
FROM processed_weather
GROUP BY year, season
ORDER BY year,
    CASE season
        WHEN 'Winter' THEN 1
        WHEN 'Spring' THEN 2
        WHEN 'Summer' THEN 3
        WHEN 'Autumn' THEN 4
    END;


-- ─── 3. Temperature anomalies ────────────────────────────────────────────────
-- All days where temperature deviated significantly from the 30-day average
SELECT
    date,
    temperature_mean,
    rolling_avg_30d,
    rolling_std_30d,
    ROUND(temp_anomaly_score::numeric, 2) AS anomaly_score,
    CASE
        WHEN temp_anomaly_score > 2  THEN 'unusually warm'
        WHEN temp_anomaly_score < -2 THEN 'unusually cold'
    END AS anomaly_type
FROM processed_weather
WHERE is_temperature_anomaly = true
ORDER BY date DESC;


-- ─── 4. Rolling 7-day average temperature ────────────────────────────────────
-- Good for a smooth trend line in dashboards
SELECT
    date,
    temperature_mean,
    ROUND(
        AVG(temperature_mean) OVER (
            ORDER BY date
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        )::numeric, 1
    ) AS rolling_7d_avg,
    ROUND(
        AVG(temperature_mean) OVER (
            ORDER BY date
            ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
        )::numeric, 1
    ) AS rolling_30d_avg
FROM processed_weather
ORDER BY date;


-- ─── 5. Year-over-year comparison ────────────────────────────────────────────
-- Compare same month across different years
SELECT
    month_name,
    month,
    year,
    ROUND(AVG(temperature_mean)::numeric, 1) AS avg_temp
FROM processed_weather
GROUP BY month_name, month, year
ORDER BY month, year;


-- ─── 6. Hottest and coldest days ever recorded ───────────────────────────────
-- Top 10 hottest days
SELECT date, temperature_max, temperature_mean, season, year
FROM processed_weather
ORDER BY temperature_max DESC NULLS LAST
LIMIT 10;

-- Top 10 coldest days
SELECT date, temperature_min, temperature_mean, season, year
FROM processed_weather
ORDER BY temperature_min ASC NULLS LAST
LIMIT 10;


-- ─── 7. Precipitation analysis ───────────────────────────────────────────────
SELECT
    year,
    month_name,
    month,
    ROUND(SUM(precipitation_sum)::numeric, 1) AS total_precip_mm,
    COUNT(*) FILTER (WHERE is_rainy_day) AS rainy_days,
    ROUND(MAX(precipitation_sum)::numeric, 1) AS max_daily_precip,
    ROUND(AVG(precipitation_sum) FILTER (WHERE is_rainy_day)::numeric, 1) AS avg_precip_on_rainy_days
FROM processed_weather
GROUP BY year, month, month_name
ORDER BY year, month;


-- ─── 8. Data quality summary ─────────────────────────────────────────────────
SELECT
    COUNT(*) AS total_records,
    COUNT(*) FILTER (WHERE passed_quality_check = true)  AS passed_qc,
    COUNT(*) FILTER (WHERE passed_quality_check = false) AS failed_qc,
    COUNT(*) FILTER (WHERE is_temperature_anomaly = true) AS anomaly_count,
    MIN(date) AS earliest_date,
    MAX(date) AS latest_date,
    COUNT(*) FILTER (WHERE temperature_mean IS NULL) AS null_temperature_count
FROM processed_weather;

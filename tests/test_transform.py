"""
test_transform.py
Unit tests for the transformation module.
"""

import sys
sys.path.insert(0, '../src')

from datetime import date
from transform import get_season, get_month_name, check_quality
from models import RawWeather


def test_get_season():
    assert get_season(12) == "Winter"
    assert get_season(1)  == "Winter"
    assert get_season(2)  == "Winter"
    assert get_season(3)  == "Spring"
    assert get_season(6)  == "Summer"
    assert get_season(9)  == "Autumn"


def test_get_month_name():
    assert get_month_name(1)  == "January"
    assert get_month_name(7)  == "July"
    assert get_month_name(12) == "December"


def test_quality_check_passes_valid_record():
    raw = RawWeather(
        date=date(2024, 6, 15),
        temperature_mean=22.5,
        precipitation_sum=0.0,
    )
    passed, notes = check_quality(raw)
    assert passed is True
    assert "passed" in notes


def test_quality_check_fails_null_temperature():
    raw = RawWeather(
        date=date(2024, 6, 15),
        temperature_mean=None,
        precipitation_sum=0.0,
    )
    passed, notes = check_quality(raw)
    assert passed is False
    assert "null" in notes


def test_quality_check_fails_extreme_temperature():
    raw = RawWeather(
        date=date(2024, 6, 15),
        temperature_mean=99.0,  # Way too hot
        precipitation_sum=0.0,
    )
    passed, notes = check_quality(raw)
    assert passed is False


def test_quality_check_fails_negative_precipitation():
    raw = RawWeather(
        date=date(2024, 6, 15),
        temperature_mean=15.0,
        precipitation_sum=-5.0,  # Impossible
    )
    passed, notes = check_quality(raw)
    assert passed is False
    assert "negative" in notes

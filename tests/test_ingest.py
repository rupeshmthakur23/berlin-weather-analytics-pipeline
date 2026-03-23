"""
test_ingest.py
Unit tests for the ingestion module.
Run with: python -m pytest tests/
"""

import pytest
from unittest.mock import patch, MagicMock
from datetime import date


# ─── Tests for parse_api_response ────────────────────────────────────────────

def test_parse_api_response_valid():
    """parse_api_response should correctly map API fields to RawWeather objects."""
    import sys
    sys.path.insert(0, '../src')
    from ingest import parse_api_response

    mock_response = {
        "latitude": 52.52,
        "longitude": 13.405,
        "daily": {
            "time": ["2024-01-01", "2024-01-02"],
            "temperature_2m_max": [5.0, 6.0],
            "temperature_2m_min": [-2.0, -1.0],
            "temperature_2m_mean": [1.5, 2.5],
            "apparent_temperature_max": [3.0, 4.0],
            "apparent_temperature_min": [-5.0, -4.0],
            "precipitation_sum": [0.0, 2.5],
            "rain_sum": [0.0, 2.5],
            "snowfall_sum": [0.0, 0.0],
            "precipitation_hours": [0.0, 3.0],
            "wind_speed_10m_max": [15.0, 20.0],
            "wind_gusts_10m_max": [25.0, 30.0],
            "wind_direction_10m_dominant": [270.0, 280.0],
            "shortwave_radiation_sum": [1.5, 2.0],
        }
    }

    records = parse_api_response(mock_response)

    assert len(records) == 2
    assert records[0].date == date(2024, 1, 1)
    assert records[0].temperature_mean == 1.5
    assert records[1].date == date(2024, 1, 2)
    assert records[1].precipitation_sum == 2.5


def test_parse_api_response_empty():
    """parse_api_response should return empty list for empty API response."""
    import sys
    sys.path.insert(0, '../src')
    from ingest import parse_api_response

    records = parse_api_response({"daily": {}})
    assert records == []


def test_parse_api_response_missing_fields():
    """parse_api_response should handle missing optional fields gracefully."""
    import sys
    sys.path.insert(0, '../src')
    from ingest import parse_api_response

    mock_response = {
        "latitude": 52.52,
        "longitude": 13.405,
        "daily": {
            "time": ["2024-06-15"],
            "temperature_2m_mean": [20.0],
            # All other fields missing — should not raise
        }
    }

    records = parse_api_response(mock_response)
    assert len(records) == 1
    assert records[0].temperature_mean == 20.0
    assert records[0].precipitation_sum is None  # Missing field = None

"""Tests for Renpho measurement mapping and historic statistics."""

from datetime import UTC, datetime

import pytest

from custom_components.renpho.const import METRICS
from custom_components.renpho.data import (
    build_profiles,
    hourly_statistics,
    numeric_value,
    statistic_id,
)


def test_build_profiles_keeps_people_and_uses_each_latest_reading() -> None:
    profiles = build_profiles(
        "100",
        "Primary",
        [{"id": 200, "accountName": "Family"}],
        [
            {"bUserId": 100, "timeStamp": 1_700_000_000, "weight": 70},
            {"bUserId": "100", "timeStamp": 1_700_000_600, "weight": 69.5},
            {"bUserId": "200", "timeStamp": 1_700_000_300, "weight": 45},
        ],
    )

    assert profiles["100"]["values"]["weight"] == 69.5
    assert profiles["200"]["name"] == "Family"
    assert profiles["200"]["values"]["weight"] == 45
    assert profiles["100"]["last_measurement"] == datetime.fromtimestamp(
        1_700_000_600, UTC
    )


def test_numeric_value_rejects_non_measurements() -> None:
    assert numeric_value("68.25") == 68.25
    assert numeric_value(True) is None
    assert numeric_value(float("nan")) is None
    assert numeric_value("not-a-number") is None


def test_hourly_statistics_aggregate_same_hour_and_skip_missing_values() -> None:
    weight = next(metric for metric in METRICS if metric.key == "weight")
    readings = [
        {"timeStamp": 1_700_000_000, "weight": 70},
        {"timeStamp": 1_700_000_500, "weight": 72},
        {"timeStamp": 1_700_003_700, "weight": None},
    ]

    statistics = hourly_statistics(readings, weight)

    assert len(statistics) == 1
    assert statistics[0]["mean"] == 71
    assert statistics[0]["min"] == 70
    assert statistics[0]["max"] == 72


def test_statistic_id_is_stable_and_uses_ha_safe_characters() -> None:
    assert statistic_id("User-123", "body_fat") == "renpho:user_123_body_fat"


@pytest.mark.parametrize("timestamp", [None, 0, "invalid", 10**30])
def test_invalid_timestamps_are_ignored(timestamp: object) -> None:
    profiles = build_profiles(
        "1",
        "Primary",
        [],
        [{"timeStamp": timestamp, "weight": 80}],
    )
    assert profiles["1"]["last_measurement"] is None

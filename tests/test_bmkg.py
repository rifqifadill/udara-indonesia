import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from ingestion.bmkg import parse

# Real BMKG response saved on 2026-12-30.
FIXTURE = Path(__file__).parent / "fixtures" / "bmkg_pm25.json"


@pytest.fixture
def payload():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_parses_every_station(payload):
    rows, errors = parse(payload)
    assert len(rows) == len(payload) == 20
    assert errors == []


def test_wib_wita_wit_become_the_same_utc_hour(payload):
    rows, _ = parse(payload)
    by_location = {row["location"]: row["measured_at"] for row in rows}
    expected = datetime(2026, 12, 30, 14, tzinfo=timezone.utc)
    for location in ("Medan", "Samarinda", "Sorong"):
        assert by_location[location] == expected
        assert by_location[location].utcoffset().total_seconds() == 0


def test_null_pm25_stays_null(payload):
    payload[0]["pm25"] = None
    rows, errors = parse(payload)
    assert rows[0]["pm25"] is None
    assert errors == []


def test_time_without_offset_is_rejected_but_others_are_kept(payload):
    payload[0]["time"] = "2026-12-30T21:00:00"
    rows, errors = parse(payload)
    assert len(rows) == 19
    assert "no UTC offset" in errors[0]


def test_missing_field_is_reported(payload):
    del payload[0]["pm25"]
    rows, errors = parse(payload)
    assert len(rows) == 19
    assert len(errors) == 1


@pytest.mark.parametrize("bad", [[], {"error": "maintenance"}, None])
def test_unexpected_response_raises(bad):
    with pytest.raises(ValueError):
        parse(bad)

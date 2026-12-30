"""Collect the latest PM2.5 reading of every BMKG station.

Run with: python -m ingestion.bmkg
Source: BMKG (https://www.bmkg.go.id)
"""
import sys
from datetime import datetime, timezone

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from ingestion.db import connect, upsert_bmkg

URL = "https://www.bmkg.go.id/publik/pm25"


def fetch() -> list[dict]:
    retry = Retry(total=4, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504])
    with requests.Session() as session:
        session.mount("https://", HTTPAdapter(max_retries=retry))
        response = session.get(URL, timeout=30)
        response.raise_for_status()
        return response.json()


def parse_station(item: dict) -> dict:
    measured_at = datetime.fromisoformat(item["time"])
    if measured_at.utcoffset() is None:
        raise ValueError(f"time has no UTC offset: {item['time']}")
    if not item["location"]:
        raise ValueError("location is empty")
    pm25 = item["pm25"]
    return {
        "location": item["location"],
        "measured_at": measured_at.astimezone(timezone.utc),
        "lat": float(item["lat"]),
        "lon": float(item["lon"]),
        "pm25": None if pm25 is None else float(pm25),
        "category": item["category"],
    }


def parse(payload: list[dict]) -> tuple[list[dict], list[str]]:
    """Return valid rows and a list of errors, so one bad station cannot
    discard the readings of all the others."""
    if not isinstance(payload, list) or not payload:
        raise ValueError("BMKG response is not a non-empty list")
    rows, errors = [], []
    for item in payload:
        try:
            rows.append(parse_station(item))
        except (KeyError, TypeError, ValueError) as exc:
            errors.append(f"{exc!r} in {item!r}")
    return rows, errors


def main() -> int:
    rows, errors = parse(fetch())
    if rows:
        with connect() as conn:
            upsert_bmkg(conn, rows)
        latest = max(row["measured_at"] for row in rows)
        missing = sum(row["pm25"] is None for row in rows)
        print(f"upserted={len(rows)} null_pm25={missing} latest={latest.isoformat()}")
    for error in errors:
        print(f"invalid station: {error}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

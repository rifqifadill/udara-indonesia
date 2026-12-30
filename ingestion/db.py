"""Database access. The connection string comes only from DATABASE_URL."""
import os

import psycopg
from dotenv import load_dotenv

# A missing reading never erases a value we already stored: BMKG keeps no
# history, so an overwritten value could not be fetched again.
UPSERT_BMKG = """
insert into raw.bmkg_pm25 (location, measured_at, lat, lon, pm25, category)
values (%(location)s, %(measured_at)s, %(lat)s, %(lon)s, %(pm25)s, %(category)s)
on conflict (location, measured_at) do update set
  lat = excluded.lat,
  lon = excluded.lon,
  pm25 = coalesce(excluded.pm25, raw.bmkg_pm25.pm25),
  category = coalesce(excluded.category, raw.bmkg_pm25.category)
"""


def connect() -> psycopg.Connection:
    load_dotenv()
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set")
    # Prepared statements are disabled because Supabase's transaction pooler
    # does not support them.
    return psycopg.connect(url, connect_timeout=15, prepare_threshold=None)


def upsert_bmkg(conn: psycopg.Connection, rows: list[dict]) -> None:
    with conn.cursor() as cur:
        cur.executemany(UPSERT_BMKG, rows)

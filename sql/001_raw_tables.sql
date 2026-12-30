create schema if not exists raw;

create table if not exists raw.bmkg_pm25 (
  location    text,
  measured_at timestamptz,
  lat         numeric,
  lon         numeric,
  pm25        numeric,
  category    text,
  ingested_at timestamptz default now(),
  primary key (location, measured_at)
);

create table if not exists raw.open_meteo_hourly (
  city_id              text,
  ts_utc               timestamptz,
  pm2_5                numeric,
  temperature_2m       numeric,
  relative_humidity_2m numeric,
  precipitation        numeric,
  wind_speed_10m       numeric,
  ingested_at          timestamptz default now(),
  primary key (city_id, ts_utc)
);

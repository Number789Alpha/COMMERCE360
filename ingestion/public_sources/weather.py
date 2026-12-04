"""
Live external public API ingestion: Open-Meteo weather (free, no key required).
Records are tagged data_class='PUBLIC_DATA'.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Dict, List

import requests
from sqlalchemy.orm import Session

import config
from backend.models.orm import DataSource, Location, WeatherObservation
from ingestion.quality import QualityCheckReport, record_ingestion_and_quality

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


def fetch_city_weather(lat: float, lon: float, timeout: int = 12) -> Dict[str, object]:
    """Fetch current weather & daily precipitation from Open-Meteo."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,precipitation,weather_code",
        "timezone": config.TIMEZONE,
    }
    resp = requests.get(OPEN_METEO_URL, params=params, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def ingest_live_weather(session: Session, cities_limit: int = 8) -> int:
    """Pull live weather for major Indian cities and upsert into weather_observations."""
    started = datetime.utcnow()
    ds = session.query(DataSource).filter_by(source_key="open_meteo_api").first()
    inserted_or_updated = 0
    errors: List[str] = []

    for city_meta in config.INDIAN_CITIES[:cities_limit]:
        loc = (
            session.query(Location)
            .filter_by(state_name=str(city_meta["state"]), city_name=str(city_meta["city"]))
            .first()
        )
        if not loc:
            continue
        try:
            payload = fetch_city_weather(float(city_meta["lat"]), float(city_meta["lon"]))
            cur = payload.get("current", {})
            temp = float(cur.get("temperature_2m", 28.0))
            precip = float(cur.get("precipitation", 0.0))
            wcode = int(cur.get("weather_code", 0))
            now_ist = datetime.now()
            obs_d = now_ist.date()
            obs_h = now_ist.hour

            existing = (
                session.query(WeatherObservation)
                .filter_by(location_id=loc.id, obs_date=obs_d, obs_hour=obs_h)
                .first()
            )
            if existing:
                existing.temperature_c = temp
                existing.precipitation_mm = precip
                existing.weather_code = wcode
                existing.is_rainy = precip > 0.5
            else:
                session.add(
                    WeatherObservation(
                        location_id=loc.id,
                        obs_date=obs_d,
                        obs_hour=obs_h,
                        temperature_c=temp,
                        precipitation_mm=precip,
                        weather_code=wcode,
                        is_rainy=precip > 0.5,
                        data_class="PUBLIC_DATA",
                    )
                )
            inserted_or_updated += 1
        except Exception as exc:
            errors.append(f"{city_meta['city']}: {exc}")

    status = "SUCCESS" if inserted_or_updated > 0 and not errors else ("PARTIAL" if inserted_or_updated > 0 else "FAILED")
    record_ingestion_and_quality(
        session=session,
        job_name="open_meteo_weather_sync",
        status=status,
        records_read=cities_limit,
        records_inserted=inserted_or_updated,
        records_rejected=len(errors),
        message="; ".join(errors) if errors else f"Updated weather for {inserted_or_updated} cities",
        started_at=started,
        quality_reports=[
            QualityCheckReport(
                check_name="weather_api_reachability",
                passed=inserted_or_updated > 0,
                metric_value=float(inserted_or_updated),
                threshold_value=1.0,
                details=f"{inserted_or_updated}/{cities_limit} cities fetched",
            )
        ],
        table_name="weather_observations",
        data_source_id=ds.id if ds else None,
    )
    return inserted_or_updated

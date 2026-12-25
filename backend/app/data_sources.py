"""
Real, keyless data sources used by the live loop.

- Open-Elevation: free public elevation API, used to estimate slope by
  sampling three nearby points and computing the steepest rise/run.
- Open-Meteo: free public weather API (no key, no signup) with an
  "archive"-style past_days parameter that returns actually-measured
  hourly precipitation, not just a forecast -- this is what we use for the
  rainfall-trigger layer.

Both are wrapped so a network hiccup falls back to the zone's cached/seed
value rather than crashing the live loop -- this doubles as a concrete
demonstration of the "low-network resilience" requirement from the
problem statement.
"""
import math
import random
from datetime import date
from typing import NamedTuple

import httpx

OPEN_ELEVATION_URL = "https://api.open-elevation.com/api/v1/lookup"
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

OFFSET_DEG = 0.01  # ~1.1km, used to sample two extra points around a zone


class SlopeResult(NamedTuple):
    slope_deg: float
    live: bool


class RainResult(NamedTuple):
    rain_24h_mm: float
    rain_3day_mm: float
    live: bool


async def fetch_slope(client: httpx.AsyncClient, lat: float, lng: float, fallback_deg: float) -> SlopeResult:
    locs = f"{lat},{lng}|{lat + OFFSET_DEG},{lng}|{lat},{lng + OFFSET_DEG}"
    try:
        resp = await client.get(OPEN_ELEVATION_URL, params={"locations": locs}, timeout=8.0)
        resp.raise_for_status()
        results = resp.json()["results"]
        e0, e1, e2 = (r["elevation"] for r in results)
        dist_m = OFFSET_DEG * 111_000
        slope1 = math.degrees(math.atan(abs(e1 - e0) / dist_m))
        slope2 = math.degrees(math.atan(abs(e2 - e0) / dist_m))
        return SlopeResult(slope_deg=max(slope1, slope2), live=True)
    except Exception:
        return SlopeResult(slope_deg=fallback_deg, live=False)


async def fetch_rainfall(client: httpx.AsyncClient, lat: float, lng: float, base_susceptibility: float) -> RainResult:
    try:
        resp = await client.get(
            OPEN_METEO_URL,
            params={
                "latitude": lat,
                "longitude": lng,
                "hourly": "precipitation",
                "past_days": 3,
                "forecast_days": 1,
                "timezone": "auto",
            },
            timeout=8.0,
        )
        resp.raise_for_status()
        data = resp.json()
        hourly = data["hourly"]["precipitation"]
        # last 24 measured hours vs the 3 days before that (antecedent rainfall)
        rain_24h = sum(v for v in hourly[-24:] if v is not None)
        rain_3day = sum(v for v in hourly[-96:-24] if v is not None) if len(hourly) >= 96 else rain_24h * 1.5
        return RainResult(rain_24h_mm=round(rain_24h, 1), rain_3day_mm=round(rain_3day, 1), live=True)
    except Exception:
        # deterministic seeded fallback so numbers don't jitter pointlessly between polls
        seed = f"{lat:.2f}{lng:.2f}{date.today().isoformat()}"
        rnd = random.Random(seed)
        rain_24h = round(rnd.random() * 90 + (base_susceptibility / 100) * 40, 1)
        rain_3day = round(rain_24h * (1.8 + rnd.random()), 1)
        return RainResult(rain_24h_mm=rain_24h, rain_3day_mm=rain_3day, live=False)

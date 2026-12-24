import asyncio
import logging
import os

import httpx
from sqlalchemy.orm import Session

from .database import SessionLocal
from .models import Zone, RiskReading
from .data_sources import fetch_slope, fetch_rainfall
from .risk_engine import compute_fusion

logger = logging.getLogger("landguard.live_loop")
logging.basicConfig(level=logging.INFO)

POLL_INTERVAL_SECONDS = int(os.getenv("LIVE_LOOP_INTERVAL_SECONDS", "600"))
NOTIFY_LEVELS = {"high", "severe"}


async def run_cycle():
    """One Fetch -> Validate -> Infer -> Rank -> Notify pass over all zones."""
    db: Session = SessionLocal()
    try:
        zones = db.query(Zone).all()
        if not zones:
            logger.warning("No zones seeded yet, skipping cycle")
            return

        previous_levels = {}
        for z in zones:
            last = (
                db.query(RiskReading)
                .filter(RiskReading.zone_id == z.id)
                .order_by(RiskReading.created_at.desc())
                .first()
            )
            previous_levels[z.id] = last.risk_level if last else None

        # ---- Fetch (concurrent) ----
        async with httpx.AsyncClient() as client:
            slope_results = await asyncio.gather(
                *[fetch_slope(client, z.lat, z.lng, z.fallback_slope_deg) for z in zones]
            )
            rain_results = await asyncio.gather(
                *[fetch_rainfall(client, z.lat, z.lng, z.base_susceptibility) for z in zones]
            )

        # ---- Validate + Infer ----
        computed = []
        for z, slope, rain in zip(zones, slope_results, rain_results):
            fusion = compute_fusion(
                base_susceptibility=z.base_susceptibility,
                slope_deg=slope.slope_deg,
                rain_24h_mm=rain.rain_24h_mm,
                rain_3day_mm=rain.rain_3day_mm,
                slope_live=slope.live,
                rain_live=rain.live,
            )
            reading = RiskReading(
                zone_id=z.id,
                slope_deg=slope.slope_deg,
                slope_live=slope.live,
                rain_24h_mm=rain.rain_24h_mm,
                rain_3day_mm=rain.rain_3day_mm,
                rain_live=rain.live,
                susceptibility_score=fusion.susceptibility_score,
                rain_score=fusion.rain_score,
                fusion_score=fusion.fusion_score,
                risk_level=fusion.risk_level,
                confidence=fusion.confidence,
            )
            db.add(reading)
            computed.append((z, fusion))
        db.commit()

        # ---- Rank ----
        computed.sort(key=lambda pair: pair[1].fusion_score, reverse=True)
        if computed:
            top_zone, top_fusion = computed[0]
            logger.info(
                "Top priority zone: %s (%s) score=%s level=%s",
                top_zone.name, top_zone.state, top_fusion.fusion_score, top_fusion.risk_level,
            )

        # ---- Notify ----
        for z, fusion in computed:
            crossed_up = fusion.risk_level in NOTIFY_LEVELS and previous_levels.get(z.id) not in NOTIFY_LEVELS
            if crossed_up:
                # Stub: swap this for a real SMS/webhook/push call (e.g. MSG91, Twilio, FCM).
                logger.warning(
                    "ALERT: %s, %s crossed into %s risk (score %s)",
                    z.name, z.state, fusion.risk_level, fusion.fusion_score,
                )
    finally:
        db.close()


async def live_loop_forever():
    while True:
        await asyncio.sleep(POLL_INTERVAL_SECONDS)
        try:
            await run_cycle()
        except Exception:
            logger.exception("Live loop cycle failed")

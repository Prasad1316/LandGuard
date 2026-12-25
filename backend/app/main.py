import asyncio
import base64
import math
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import desc
from sqlalchemy.orm import Session

from . import models, schemas
from .database import engine, get_db, Base
from .seed import seed_if_empty
from .scheduler import live_loop_forever, run_cycle

MAX_PHOTO_BYTES = 3 * 1024 * 1024  # 3MB, generous for a demo photo upload


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = next(get_db())
    seed_if_empty(db)
    db.close()
    await run_cycle()  # populate risk data immediately so the UI isn't empty on first load
    task = asyncio.create_task(live_loop_forever())
    yield
    task.cancel()


app = FastAPI(title="LANDGUARD API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten to the real frontend origin before deploying beyond localhost
    allow_methods=["*"],
    allow_headers=["*"],
)


def latest_reading(db: Session, zone_id: str) -> models.RiskReading | None:
    return (
        db.query(models.RiskReading)
        .filter(models.RiskReading.zone_id == zone_id)
        .order_by(desc(models.RiskReading.created_at))
        .first()
    )


def nearest_zone(db: Session, lat: float | None, lng: float | None) -> models.Zone | None:
    if lat is None or lng is None:
        return None
    zones = db.query(models.Zone).all()
    if not zones:
        return None
    return min(zones, key=lambda z: math.hypot(z.lat - lat, z.lng - lng))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/zones", response_model=list[schemas.ZoneWithRisk])
def list_zones(db: Session = Depends(get_db)):
    zones = db.query(models.Zone).all()
    out = []
    for z in zones:
        reading = latest_reading(db, z.id)
        out.append(schemas.ZoneWithRisk(zone=z, risk=reading))
    return out


@app.get("/zones/{zone_id}", response_model=schemas.ZoneWithRisk)
def get_zone(zone_id: str, db: Session = Depends(get_db)):
    z = db.get(models.Zone, zone_id)
    if not z:
        raise HTTPException(404, "Zone not found")
    return schemas.ZoneWithRisk(zone=z, risk=latest_reading(db, zone_id))


@app.get("/alerts", response_model=list[schemas.ZoneWithRisk])
def alerts(db: Session = Depends(get_db)):
    zones = db.query(models.Zone).all()
    rows = []
    for z in zones:
        reading = latest_reading(db, z.id)
        if reading and reading.risk_level in ("high", "severe"):
            rows.append(schemas.ZoneWithRisk(zone=z, risk=reading))
    rows.sort(key=lambda r: r.risk.fusion_score, reverse=True)
    return rows


@app.get("/roads", response_model=list[schemas.RoadOut])
def roads(db: Session = Depends(get_db)):
    segments = db.query(models.RoadSegment).all()
    out = []
    for seg in segments:
        reading = latest_reading(db, seg.near_zone_id)
        risky = bool(reading and reading.risk_level in ("high", "severe"))
        out.append(schemas.RoadOut(id=seg.id, name=seg.name, near_zone_id=seg.near_zone_id,
                                    status="at_risk" if risky else "clear"))
    return out


@app.get("/reports", response_model=list[schemas.ReportOut])
def list_reports(db: Session = Depends(get_db)):
    return db.query(models.Report).order_by(desc(models.Report.created_at)).limit(100).all()


@app.post("/reports", response_model=schemas.ReportOut)
def create_report(payload: schemas.ReportIn, db: Session = Depends(get_db)):
    if payload.photo_data_url:
        # crude size guard on the base64 payload before we store it
        header, _, b64 = payload.photo_data_url.partition(",")
        if b64 and len(base64.b64decode(b64[: MAX_PHOTO_BYTES // 3 * 4])) > MAX_PHOTO_BYTES:
            raise HTTPException(413, "Photo too large for this demo endpoint")

    zone = nearest_zone(db, payload.lat, payload.lng)
    report = models.Report(
        description=payload.description,
        lat=payload.lat,
        lng=payload.lng,
        nearest_zone_id=zone.id if zone else None,
        photo_data_url=payload.photo_data_url,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@app.post("/admin/run-cycle")
async def trigger_cycle():
    """Manually kick the live loop -- handy for demos instead of waiting for the poll interval."""
    await run_cycle()
    return {"status": "cycle complete"}

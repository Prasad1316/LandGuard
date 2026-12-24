from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.sql import func
from .database import Base


class Zone(Base):
    """A monitored NER settlement / hotspot. Static reference data, seeded on startup."""
    __tablename__ = "zones"

    id = Column(String, primary_key=True)  # e.g. "aizawl"
    name = Column(String, nullable=False)
    state = Column(String, nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    base_susceptibility = Column(Float, nullable=False)  # 0-100, illustrative GSI-informed baseline
    fallback_slope_deg = Column(Float, nullable=False)


class RiskReading(Base):
    """One computed risk snapshot for a zone, produced by the live loop."""
    __tablename__ = "risk_readings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    zone_id = Column(String, ForeignKey("zones.id"), nullable=False, index=True)
    slope_deg = Column(Float)
    slope_live = Column(Boolean, default=False)
    rain_24h_mm = Column(Float)
    rain_3day_mm = Column(Float)
    rain_live = Column(Boolean, default=False)
    susceptibility_score = Column(Float)
    rain_score = Column(Float)
    fusion_score = Column(Float)
    risk_level = Column(String)  # low | moderate | high | severe
    confidence = Column(Float)   # 0-1, lower when any input fell back to cached/simulated data
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)


class Report(Base):
    """Citizen / field-officer report."""
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    description = Column(Text, nullable=False)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    nearest_zone_id = Column(String, ForeignKey("zones.id"), nullable=True)
    photo_data_url = Column(Text, nullable=True)  # small demo images only; swap for object storage in production
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class RoadSegment(Base):
    """A named road/highway segment whose status is derived from its nearest zone's risk."""
    __tablename__ = "road_segments"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    near_zone_id = Column(String, ForeignKey("zones.id"), nullable=False)

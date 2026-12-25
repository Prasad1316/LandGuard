from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class ZoneOut(BaseModel):
    id: str
    name: str
    state: str
    lat: float
    lng: float
    base_susceptibility: float
    model_config = ConfigDict(from_attributes=True)


class RiskReadingOut(BaseModel):
    zone_id: str
    slope_deg: float
    slope_live: bool
    rain_24h_mm: float
    rain_3day_mm: float
    rain_live: bool
    susceptibility_score: float
    rain_score: float
    fusion_score: float
    risk_level: str
    confidence: float
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ZoneWithRisk(BaseModel):
    zone: ZoneOut
    risk: Optional[RiskReadingOut] = None


class ReportIn(BaseModel):
    description: str
    lat: Optional[float] = None
    lng: Optional[float] = None
    photo_data_url: Optional[str] = None


class ReportOut(BaseModel):
    id: int
    description: str
    lat: Optional[float]
    lng: Optional[float]
    nearest_zone_id: Optional[str]
    photo_data_url: Optional[str]
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class RoadOut(BaseModel):
    id: str
    name: str
    near_zone_id: str
    status: str  # "clear" | "at_risk", derived at request time from the zone's latest risk

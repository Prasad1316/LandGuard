"""
The two-layer risk model, matching the SENSE -> PREDICT step of the
LANDGUARD approach:

  susceptibility = 0.6 * static_baseline + 0.4 * slope_factor      (static layer)
  rain_score     = weighted 24h + 3-day antecedent rainfall        (dynamic layer)
  fusion         = 0.4 * susceptibility + 0.6 * rain_score         (rainfall weighted
                                                                     higher: it's the
                                                                     immediate trigger)

This is a transparent, explainable stand-in for the real ensemble (a
trained susceptibility classifier + a calibrated rainfall-threshold
model). Swapping either half out for a trained model later doesn't
change anything downstream -- the API and frontend only care about the
fusion_score / risk_level / confidence contract below.
"""
from dataclasses import dataclass


@dataclass
class FusionResult:
    susceptibility_score: float
    rain_score: float
    fusion_score: float
    risk_level: str
    confidence: float


def risk_level_for(score: float) -> str:
    if score >= 75:
        return "severe"
    if score >= 55:
        return "high"
    if score >= 30:
        return "moderate"
    return "low"


def compute_fusion(
    base_susceptibility: float,
    slope_deg: float,
    rain_24h_mm: float,
    rain_3day_mm: float,
    slope_live: bool,
    rain_live: bool,
) -> FusionResult:
    slope_factor = min(1.0, slope_deg / 45.0) * 100
    susceptibility = 0.6 * base_susceptibility + 0.4 * slope_factor

    rain_score = min(100.0, (rain_24h_mm / 100.0) * 60 + (rain_3day_mm / 250.0) * 40)

    fusion = 0.4 * susceptibility + 0.6 * rain_score

    # confidence drops when either input had to fall back to cached/simulated data
    confidence = 1.0
    if not slope_live:
        confidence -= 0.15
    if not rain_live:
        confidence -= 0.25

    return FusionResult(
        susceptibility_score=round(susceptibility, 1),
        rain_score=round(rain_score, 1),
        fusion_score=round(fusion, 1),
        risk_level=risk_level_for(fusion),
        confidence=round(max(0.3, confidence), 2),
    )

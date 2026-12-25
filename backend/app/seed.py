from sqlalchemy.orm import Session
from .models import Zone, RoadSegment

# Baseline susceptibility (0-100) is an illustrative ranking informed by GSI's
# published NER landslide-frequency pattern (Mizoram highest, Assam plains
# lowest) -- NOT the actual GSI zonation polygons. Swap this seed for a real
# join against GSI's Bhukosh/NGDR susceptibility layer in production.
ZONES = [
    dict(id="aizawl", name="Aizawl", state="Mizoram", lat=23.7271, lng=92.7176, base_susceptibility=88, fallback_slope_deg=31),
    dict(id="gangtok", name="Gangtok", state="Sikkim", lat=27.3389, lng=88.6065, base_susceptibility=82, fallback_slope_deg=29),
    dict(id="mangan", name="Mangan", state="Sikkim", lat=27.5117, lng=88.5322, base_susceptibility=85, fallback_slope_deg=33),
    dict(id="itanagar", name="Itanagar", state="Arunachal Pradesh", lat=27.0844, lng=93.6053, base_susceptibility=78, fallback_slope_deg=27),
    dict(id="shillong", name="Shillong", state="Meghalaya", lat=25.5788, lng=91.8933, base_susceptibility=70, fallback_slope_deg=23),
    dict(id="kohima", name="Kohima", state="Nagaland", lat=25.6751, lng=94.1086, base_susceptibility=65, fallback_slope_deg=22),
    dict(id="imphal", name="Imphal", state="Manipur", lat=24.8170, lng=93.9368, base_susceptibility=55, fallback_slope_deg=18),
    dict(id="agartala", name="Agartala", state="Tripura", lat=23.8315, lng=91.2868, base_susceptibility=35, fallback_slope_deg=10),
    dict(id="guwahati", name="Guwahati", state="Assam", lat=26.1445, lng=91.7362, base_susceptibility=25, fallback_slope_deg=7),
]

ROADS = [
    dict(id="nh306", name="NH-306 (Aizawl approach)", near_zone_id="aizawl"),
    dict(id="nh10", name="NH-10 (Gangtok-Rangpo)", near_zone_id="gangtok"),
    dict(id="sikkim-north", name="North Sikkim Highway (Mangan)", near_zone_id="mangan"),
    dict(id="nh415", name="NH-415 (Itanagar link)", near_zone_id="itanagar"),
    dict(id="gs-road", name="GS Road (Shillong-Guwahati)", near_zone_id="shillong"),
]


def seed_if_empty(db: Session):
    if db.query(Zone).count() == 0:
        db.add_all(Zone(**z) for z in ZONES)
        db.commit()
    if db.query(RoadSegment).count() == 0:
        db.add_all(RoadSegment(**r) for r in ROADS)
        db.commit()

export type RiskLevel = "low" | "moderate" | "high" | "severe";

export interface Zone {
  id: string;
  name: string;
  state: string;
  lat: number;
  lng: number;
  base_susceptibility: number;
}

export interface RiskReading {
  zone_id: string;
  slope_deg: number;
  slope_live: boolean;
  rain_24h_mm: number;
  rain_3day_mm: number;
  rain_live: boolean;
  susceptibility_score: number;
  rain_score: number;
  fusion_score: number;
  risk_level: RiskLevel;
  confidence: number;
  created_at: string;
}

export interface ZoneWithRisk {
  zone: Zone;
  risk: RiskReading | null;
}

export interface RoadStatus {
  id: string;
  name: string;
  near_zone_id: string;
  status: "clear" | "at_risk";
}

export interface Report {
  id: number;
  description: string;
  lat: number | null;
  lng: number | null;
  nearest_zone_id: string | null;
  photo_data_url: string | null;
  created_at: string;
}

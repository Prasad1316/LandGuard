import { useEffect, useRef } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import type { ZoneWithRisk, Report } from "../lib/types";

const COLORS: Record<string, string> = {
  low: "#4C6B4F",
  moderate: "#D9A83D",
  high: "#D9752E",
  severe: "#C23B3B",
};

// A plain raster style pointed at OSM's tile server -- needs no API key,
// unlike MapLibre's own demo vector styles which require a token.
const OSM_STYLE: maplibregl.StyleSpecification = {
  version: 8,
  sources: {
    osm: {
      type: "raster",
      tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
      tileSize: 256,
      attribution: "&copy; OpenStreetMap contributors",
    },
  },
  layers: [{ id: "osm", type: "raster", source: "osm" }],
};

export default function RiskMap({ zones, reports }: { zones: ZoneWithRisk[]; reports: Report[] }) {
  const mapContainer = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const markersRef = useRef<maplibregl.Marker[]>([]);

  useEffect(() => {
    if (!mapContainer.current || mapRef.current) return;
    mapRef.current = new maplibregl.Map({
      container: mapContainer.current,
      style: OSM_STYLE,
      center: [92.5, 25.8],
      zoom: 5.4,
    });
    mapRef.current.addControl(new maplibregl.NavigationControl(), "top-right");
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    markersRef.current.forEach((m) => m.remove());
    markersRef.current = [];

    zones.forEach(({ zone, risk }) => {
      const color = risk ? COLORS[risk.risk_level] : "#999";
      const el = document.createElement("div");
      el.style.width = "18px";
      el.style.height = "18px";
      el.style.borderRadius = "50%";
      el.style.background = color;
      el.style.border = "2px solid white";
      el.style.boxShadow = "0 0 4px rgba(0,0,0,0.4)";

      const popupHtml = risk
        ? `<b>${zone.name}, ${zone.state}</b><br/>Risk: <b>${risk.risk_level}</b> (score ${risk.fusion_score}/100)<br/>
           Confidence: ${(risk.confidence * 100).toFixed(0)}%<br/>
           Rain 24h: ${risk.rain_24h_mm}mm ${risk.rain_live ? "(live)" : "(simulated)"}<br/>
           Slope: ${risk.slope_deg.toFixed(1)}&deg; ${risk.slope_live ? "(live)" : "(cached)"}`
        : `<b>${zone.name}</b><br/>No reading yet`;

      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([zone.lng, zone.lat])
        .setPopup(new maplibregl.Popup({ offset: 12 }).setHTML(popupHtml))
        .addTo(map);
      markersRef.current.push(marker);
    });

    reports.forEach((r) => {
      if (r.lat == null || r.lng == null) return;
      const el = document.createElement("div");
      el.textContent = "📍";
      el.style.fontSize = "16px";
      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([r.lng, r.lat])
        .setPopup(new maplibregl.Popup({ offset: 12 }).setHTML(`<b>Citizen report</b><br/>${r.description}`))
        .addTo(map);
      markersRef.current.push(marker);
    });
  }, [zones, reports]);

  return <div id="map" ref={mapContainer} />;
}

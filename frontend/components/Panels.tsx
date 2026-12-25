import { useState } from "react";
import type { ZoneWithRisk, RoadStatus, Report } from "../lib/types";
import { api } from "../lib/api";

export function AlertsCard({ alerts }: { alerts: ZoneWithRisk[] }) {
  return (
    <div className="card">
      <h2>Active Alerts</h2>
      {alerts.length === 0 && <div className="empty">No zones above moderate risk right now.</div>}
      {alerts.map(({ zone, risk }) => (
        <div className="row" key={zone.id}>
          <div>
            <div className="name">{zone.name}, {zone.state}</div>
            <div className="meta">score {risk?.fusion_score}/100 · confidence {((risk?.confidence ?? 0) * 100).toFixed(0)}%</div>
          </div>
          <span className={`badge ${risk?.risk_level}`}>{risk?.risk_level}</span>
        </div>
      ))}
    </div>
  );
}

export function ZoneListCard({ zones }: { zones: ZoneWithRisk[] }) {
  const sorted = [...zones].sort((a, b) => (b.risk?.fusion_score ?? 0) - (a.risk?.fusion_score ?? 0));
  return (
    <div className="card">
      <h2>Zone Risk (ranked)</h2>
      {sorted.map(({ zone, risk }) => (
        <div className="row" key={zone.id}>
          <div>
            <div className="name">{zone.name}</div>
            <div className="meta">{zone.state} · score {risk?.fusion_score ?? "-"}/100</div>
          </div>
          {risk && <span className={`badge ${risk.risk_level}`}>{risk.risk_level}</span>}
        </div>
      ))}
    </div>
  );
}

export function RoadsCard({ roads }: { roads: RoadStatus[] }) {
  return (
    <div className="card">
      <h2>Road Connectivity</h2>
      {roads.map((r) => (
        <div className="row" key={r.id}>
          <span>{r.name}</span>
          <span className={`status ${r.status}`}>{r.status === "at_risk" ? "At risk" : "Clear"}</span>
        </div>
      ))}
    </div>
  );
}

export function ReportCard({ reports, onSubmitted }: { reports: Report[]; onSubmitted: () => void }) {
  const [desc, setDesc] = useState("");
  const [lat, setLat] = useState("");
  const [lng, setLng] = useState("");
  const [photo, setPhoto] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const useMyLocation = () => {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition((pos) => {
      setLat(pos.coords.latitude.toFixed(4));
      setLng(pos.coords.longitude.toFixed(4));
    });
  };

  const onPhotoChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => setPhoto(reader.result as string);
    reader.readAsDataURL(file);
  };

  const submit = async () => {
    if (!desc.trim()) return;
    setSubmitting(true);
    try {
      await api.submitReport({
        description: desc.trim(),
        lat: lat ? parseFloat(lat) : undefined,
        lng: lng ? parseFloat(lng) : undefined,
        photo_data_url: photo ?? undefined,
      });
      setDesc(""); setLat(""); setLng(""); setPhoto(null);
      onSubmitted();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="card">
      <h2>Citizen / Field Report</h2>
      <label>What did you observe?</label>
      <textarea value={desc} onChange={(e) => setDesc(e.target.value)}
        placeholder="e.g. Crack across NH-306 near Aizawl, slow slope movement" />
      <div style={{ display: "flex", gap: 6, margin: "8px 0" }}>
        <input type="number" placeholder="Lat" value={lat} onChange={(e) => setLat(e.target.value)} />
        <input type="number" placeholder="Lng" value={lng} onChange={(e) => setLng(e.target.value)} />
      </div>
      <label>Photo (optional)</label>
      <input type="file" accept="image/*" onChange={onPhotoChange} />
      <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
        <button type="button" className="secondary" onClick={useMyLocation}>📍 Use my location</button>
        <button type="button" onClick={submit} disabled={submitting}>{submitting ? "Submitting..." : "Submit report"}</button>
      </div>
      <div style={{ marginTop: 12 }}>
        {reports.slice(0, 6).map((r) => (
          <div key={r.id} style={{ fontSize: 12.5, borderBottom: "1px solid var(--border)", padding: "6px 0" }}>
            <b>{new Date(r.created_at).toLocaleString()}</b>
            <div>{r.description}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

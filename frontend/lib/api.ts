import type { ZoneWithRisk, RoadStatus, Report } from "./types";

// In the browser this must point at a URL the browser itself can reach --
// with the provided docker-compose.yml that's the published localhost:8000
// port, not the backend's in-network hostname. Override at build/run time
// via NEXT_PUBLIC_API_URL if you deploy this anywhere else.
export const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function getJSON<T>(path: string): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`${path} failed: ${res.status}`);
  return res.json();
}

export const api = {
  zones: () => getJSON<ZoneWithRisk[]>("/zones"),
  alerts: () => getJSON<ZoneWithRisk[]>("/alerts"),
  roads: () => getJSON<RoadStatus[]>("/roads"),
  reports: () => getJSON<Report[]>("/reports"),
  submitReport: async (payload: { description: string; lat?: number; lng?: number; photo_data_url?: string }) => {
    const res = await fetch(`${API_URL}/reports`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`submit report failed: ${res.status}`);
    return res.json() as Promise<Report>;
  },
};

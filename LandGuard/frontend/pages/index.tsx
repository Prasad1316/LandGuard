import { useCallback, useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { api } from "../lib/api";
import type { ZoneWithRisk, RoadStatus, Report } from "../lib/types";
import { AlertsCard, ZoneListCard, RoadsCard, ReportCard } from "../components/Panels";

// maplibre-gl touches `window` at import time, so it must be a client-only import
const RiskMap = dynamic(() => import("../components/RiskMap"), { ssr: false });

const POLL_MS = 30_000;

export default function Home() {
  const [zones, setZones] = useState<ZoneWithRisk[]>([]);
  const [alerts, setAlerts] = useState<ZoneWithRisk[]>([]);
  const [roads, setRoads] = useState<RoadStatus[]>([]);
  const [reports, setReports] = useState<Report[]>([]);
  const [connected, setConnected] = useState(true);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const refresh = useCallback(async () => {
    try {
      const [z, a, r, rep] = await Promise.all([api.zones(), api.alerts(), api.roads(), api.reports()]);
      setZones(z); setAlerts(a); setRoads(r); setReports(rep);
      setConnected(true);
      setLastUpdated(new Date());
    } catch (e) {
      setConnected(false);
    }
  }, []);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, POLL_MS);
    return () => clearInterval(id);
  }, [refresh]);

  return (
    <div className="app">
      <header>
        <div>
          <h1>LANDGUARD — Live Risk Intelligence for the Northeast</h1>
          <div className="sub">SIH26001 · AI-based early warning and landslide risk monitoring for NER</div>
        </div>
        <div className="live-dot">
          <i style={{ background: connected ? "var(--moss)" : "var(--severe)" }} />
          {connected ? "LIVE" : "Backend unreachable"}
          {lastUpdated && <span style={{ color: "var(--muted)", fontWeight: 400 }}>
            &nbsp;· updated {lastUpdated.toLocaleTimeString()}
          </span>}
        </div>
      </header>
      <main>
        <RiskMap zones={zones} reports={reports} />
        <div className="panel">
          <AlertsCard alerts={alerts} />
          <ZoneListCard zones={zones} />
          <RoadsCard roads={roads} />
          <ReportCard reports={reports} onSubmitted={refresh} />
        </div>
      </main>
    </div>
  );
}

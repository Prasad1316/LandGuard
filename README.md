# LANDGUARD — AI-Powered Landslide Intelligence & Early Warning for NER

SIH26001 prototype. Matches the SENSE → PREDICT → EXPLAIN → ACT loop:
data comes in, a fusion model scores risk, every score is explainable,
and the dashboard turns that into alerts, ranked zones, road status,
and a citizen-reporting loop.

## Quick start

```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000 (docs at http://localhost:8000/docs)
- Postgres/PostGIS: localhost:5432 (user/pass/db: `landguard`)

First boot takes a minute — Postgres has to become healthy before the
backend starts, and the backend seeds its 9 NER monitoring zones and
runs one full risk cycle before serving data, so the dashboard isn't
empty on first load.

**I have not been able to run this exact `docker compose up` myself** —
I built and tested the backend and frontend separately in a sandboxed
environment without a Docker daemon (see "What I actually verified"
below), so treat first boot as the first real integration test. If
something breaks, the most likely culprits are dependency version
drift (`pip`/`npm` package updates) or a network/firewall block on the
two external APIs listed below — the app should stay usable either way
(everything degrades to simulated data), but tell me what you see and
I'll fix it.

## What I actually verified in isolation

- **Backend**: booted with `uvicorn` against SQLite instead of Postgres
  (no Docker network available in my sandbox), seeded zones, ran a full
  fetch → validate → infer → rank → notify cycle, and hit every route
  (`/zones`, `/alerts`, `/roads`, `POST /reports`, `/admin/run-cycle`) —
  all returned correct data. The external APIs (Open-Elevation,
  Open-Meteo) were themselves unreachable from my sandbox's network
  allowlist, so I directly exercised the fallback-to-simulated-data
  path, not the live-fetch path — try `/admin/run-cycle` after boot to
  confirm you're getting `slope_live`/`rain_live: true` in `/zones`.
- **Frontend**: `npm run build` compiles clean (TypeScript strict mode,
  zero errors), and I booted `next start` against the live backend and
  confirmed the page serves and both processes can reach each other.
  I have not visually rendered the map/UI in a browser myself.
- **Not yet tested**: the actual `docker compose up` multi-container
  boot, Postgres persistence across restarts, and the UI's visual
  layout in a real browser.

## Architecture

```
Data sources          Feature/risk engine         Decision layer
------------          --------------------        --------------
Open-Elevation   -->   slope factor          \
Open-Meteo       -->   rainfall (24h+3day)    >-- fusion_score --> risk_level
zone baseline    -->   static susceptibility /                  --> /alerts
                                                                 --> /roads status
Citizen reports  ---------------------------------------------> nearest-zone tag
```

- `backend/app/risk_engine.py` — the actual scoring formulas, documented inline.
- `backend/app/data_sources.py` — the two live, keyless external APIs, each
  with a deterministic simulated fallback if the network call fails.
- `backend/app/scheduler.py` — the live loop: **Fetch → Validate → Infer →
  Rank → Notify**, every `LIVE_LOOP_INTERVAL_SECONDS` (default 600s/10min).
  Runs once immediately on startup too, so the UI has data right away.
- `backend/app/seed.py` — the 9 monitoring zones and 5 road segments. The
  `base_susceptibility` values are an illustrative ranking informed by GSI's
  published NER hotspot pattern (Mizoram highest, Assam plains lowest) —
  **not** the real GSI zonation polygons. Swapping the seed for a real
  join against GSI's Bhukosh/NGDR susceptibility layer is the natural
  next step toward production.
- `frontend/` — Next.js + TypeScript, MapLibre GL map (raster OSM tiles,
  no API key needed), polling the backend every 30s.

## What's real vs. simulated right now

| Layer | Status |
|---|---|
| Slope (terrain) | Real, live (Open-Elevation), falls back to a per-zone cached value |
| Rainfall (24h + 3-day) | Real, live, measured (not forecast) precipitation via Open-Meteo, falls back to a seeded simulated value |
| Static susceptibility baseline | Illustrative ranking, not real GSI polygons |
| Road connectivity | Derived from nearest zone's risk, not a live OSM/NHAI feed |
| Alerts / notify | Logged server-side; no real SMS/push wired up yet |
| Citizen reports | Fully real and working — stored in Postgres, tagged to nearest zone |

## Extending it

- **Real susceptibility**: replace `seed.py`'s constants with a lookup
  against GSI's NLSM polygons (download from Bhukosh/NGDR) using the
  zone's lat/lng.
- **Live road status**: swap the nearest-zone heuristic in `main.py`'s
  `/roads` route for a live Overpass API query against OSM's road graph.
- **Real alerts**: replace the `logger.warning(...)` stub in
  `scheduler.py`'s Notify step with a call to Twilio/MSG91 (SMS) or a
  push provider.
- **Trained ML**: `risk_engine.py`'s formulas are a transparent stand-in
  for a trained susceptibility classifier + calibrated rainfall-threshold
  model — the API/frontend contract (`fusion_score`, `risk_level`,
  `confidence`) doesn't need to change when you swap the internals.

## Environment variables

| Var | Where | Default | Purpose |
|---|---|---|---|
| `DATABASE_URL` | backend | `postgresql://landguard:landguard@db:5432/landguard` | Postgres connection string |
| `LIVE_LOOP_INTERVAL_SECONDS` | backend | `600` | How often the live loop re-polls all zones |
| `NEXT_PUBLIC_API_URL` (build arg) | frontend | `http://localhost:8000` | Where the *browser* reaches the API — must be a host-reachable URL, not the Docker-internal hostname, since this runs in the user's browser, not in the container network |

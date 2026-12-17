# AccessFlow

Every service. One accessible journey.

AccessFlow plans a visit to a hospital, a bank, or a government office as one journey: the service, the person’s mobility requirements, a route taken from that building’s records, checkpoint check-ins, and a change of route when a verified facility goes down.

## Problem

People with mobility disabilities often have to discover, on arrival, whether the entrance, the corridor, the elevator, or the counter will actually work for them. A street map does not know that. A generic “this building is accessible” badge hides the difference between a verified ramp, an unknown toilet, and an elevator that stopped this morning.

## Solution

AccessFlow keeps those facts on the facility. A person sets what is mandatory and what is only a preference. The journey engine walks the building graph, refuses connections that break a mandatory rule or a verified outage, and will not describe an unknown or unverified link as accessible. Staff can report what they see. An administrator verifies it before any active journey is asked to change. If no verified alternative exists, the app says so and offers staff help.

The three institutions in this repository are fictional sample data.

## Main features

- Accounts for visitors, staff, and administrators, with server-side role checks.
- Accessibility profile: mandatory constraints separate from preferences.
- Institution and service discovery loaded from the API.
- Dijkstra routing over building connections, with distance, stairs, ramps, elevators, surface, status, and verification.
- Journey review, start, progress, and completion stored in SQLite.
- QR checkpoints (`AFCHK:` codes only, no personal data) plus manual code entry. A scan does not mark a stop complete by itself.
- Live journey with a large instruction, optional speech, a map, and a text route list.
- Assistance requests that staff accept, answer, and resolve.
- Facility reports that stay pending until an administrator verifies them, then recheck only the journeys that use the affected place.
- Administrator tools for institutions, buildings, locations, connections, services, checkpoints, and analytics counted from the database.

## Architecture

```mermaid
flowchart LR
  subgraph client [Browser]
    React[React and Vite]
  end
  subgraph api [FastAPI]
    Auth[Auth and roles]
    Catalog[Institutions and buildings]
    Engine[Route engine]
    Ops[Assistance and disruptions]
  end
  DB[(SQLite)]
  React -->|REST /api| Auth
  React --> Catalog
  React --> Engine
  React --> Ops
  Auth --> DB
  Catalog --> DB
  Engine --> DB
  Ops --> DB
```

The React app talks only to the API. In local development Vite proxies `/api` to `127.0.0.1:8000`. Business rules live in `backend/app/services`, not in the route functions.

## Technology

- Frontend: React 18, Vite, JavaScript, Tailwind CSS, React Router, Lucide, Recharts, html5-qrcode.
- Backend: Python, FastAPI, SQLAlchemy, SQLite, Pydantic, PyJWT, a custom Dijkstra implementation, the `qrcode` library.
- Tests: pytest.

## Database

SQLite file `backend/accessflow.db` (gitignored). Foreign keys are enabled. Tables:

`users`, `accessibility_profiles`, `institutions`, `buildings`, `floors`, `locations`, `connections`, `accessibility_features`, `services`, `service_steps`, `journeys`, `journey_steps`, `journey_progress`, `qr_checkpoints`, `facility_reports`, `assistance_requests`, `notifications`.

Connections store both directions, distance, stairs, step-free, ramp, elevator dependency, surface, operational status, and verification. A journey stores the chosen steps and a proposed replacement until the person accepts it.

## Installation

Requirements: Python 3.11+ and Node 20+.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The API creates the database and, when `AUTO_SEED=1` and there are no users, loads the sample institutions.

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Environment

Backend `backend/.env`:

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | JWT signing secret. Replace before any shared deployment. |
| `DATABASE_URL` | Default `sqlite:///./accessflow.db`. |
| `CORS_ORIGINS` | Comma-separated browser origins. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Default 720. |
| `AUTO_SEED` | `1` seeds an empty database. Tests set `0`. |
| `DEMO_PASSWORD` | Password for the three sample accounts. |

Frontend `frontend/.env`:

| Variable | Purpose |
| --- | --- |
| `VITE_API_URL` | Leave empty locally so the Vite proxy is used. Set to the API origin, with no trailing slash, for a production build. |

## Demo access

These accounts are created by the seed script. They are not production users.

| Role | Email | Password |
| --- | --- | --- |
| User | maya@accessflow.dev | AccessFlow123! |
| Staff | samuel@accessflow.dev | AccessFlow123! |
| Admin | priya@accessflow.dev | AccessFlow123! |

Maya’s profile requires step-free routes and prefers elevators. Samuel is limited to AccessFlow City Hospital. Priya can manage all three sample institutions.

Sample checkpoint codes include `HOSP-REG`, `HOSP-ELEV`, `HOSP-CONSULT`, `BANK-SERVICE`, and `GOV-CERT`.

A two-minute demo script is in [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md).

## Deployment

This repository is not deployed. There is no public project URL yet.

Frontend, Vercel:

1. Set the project root to `frontend`.
2. Build command `npm run build`, output `dist`.
3. Set `VITE_API_URL` to the API origin before building. Vite reads it at build time.
4. `frontend/vercel.json` rewrites client routes to `index.html`.

Backend, Render:

1. `render.yaml` defines a Python web service with root `backend`.
2. Set `CORS_ORIGINS` to the Vercel origin.
3. Set `DEMO_PASSWORD` yourself. `SECRET_KEY` is generated by Render.
4. The database path is `sqlite:////var/data/accessflow.db` on a persistent disk mounted at `/var/data`.

Do not use an ephemeral filesystem for this SQLite file. Render’s free instance type does not keep a disk. Use a plan that supports a persistent disk, or move `DATABASE_URL` to a hosted database and keep the same SQLAlchemy models. Do not commit `.env` or a real `SECRET_KEY`.

## Screenshots

![Landing](docs/screenshots/landing.png)

![User dashboard](docs/screenshots/dashboard.png)

![Journey planner and building map](docs/screenshots/planner.png)

![Route update after a verified elevator outage](docs/screenshots/disruption.png)

![Mobile dashboard](docs/screenshots/mobile-dashboard.png)

## Commands

```powershell
cd backend
.\.venv\Scripts\python -m pytest
cd ..\frontend
npm run build
```

## Known limitations

- Sample buildings only. Unknown status is shown as unknown, never as accessible.
- QR checkpoints identify a posted code. They are not continuous location tracking.
- Speech synthesis is optional and is not required to follow a journey.
- Map labels on a busy floor can overlap. The route list carries the same information.
- The demo password and seed data are for local demonstration.

The latest pass, including what was fixed and what was not automated, is in [docs/TEST_REPORT.md](docs/TEST_REPORT.md). Colors, type, and components are in [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md).

## Later

- Hosted Postgres so more than one API instance can share state.
- Per-institution staff assignment beyond the single hospital used in the seed.
- Printed checkpoint sheets generated for a whole floor at once.
- A calmer label layout when many rooms share one floor.

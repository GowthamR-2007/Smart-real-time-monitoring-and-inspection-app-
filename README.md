# Smart Real-Time Monitoring & Inspection App

A full-stack operational monitoring, digital inspection, defect/issue tracking, real-time alerting, and analytics platform built with **React + Vite + Tailwind CSS + Recharts + Leaflet** and **Python + Flask + Flask-SocketIO + SQLAlchemy + PostgreSQL**.

---

## Key Features

- **Role-Based Access Control (RBAC)** enforced in both backend API endpoints and frontend navigation:
  - **ADMIN**: Full platform control (users, roles, locations, assets, inspection templates, inspection assignments, thresholds, alerts, system settings).
  - **INSPECTOR**: Execute assigned inspections, complete Pass/Fail/N/A checklists (with mandatory remarks on Fail), upload photographic evidence, report/update issues, acknowledge alerts.
  - **VIEWER**: Read-only access to dashboards, live monitoring, inspection history, alerts, and reports/exports.
- **Authentication & Security**: JWT access tokens with server-side token blocklist on logout, Werkzeug password hashing, admin-controlled/restricted registration (`VIEWER` only), password reset flow, magic-byte + extension validation for image uploads, and environment-driven secrets.
- **Live Telemetry & Sensor Simulation**:
  - Real-time temperature, humidity, and pressure monitoring via **Flask-SocketIO**.
  - Built-in **DEMO / SIMULATED DATA** generator (clearly labeled in payloads and UI) when physical IoT hardware is unavailable.
  - Ready for physical IoT integration via `POST /api/monitoring/ingest` (API key or JWT) and `MQTTAdapter`.
  - Configurable warning & critical thresholds that automatically persist alerts in PostgreSQL and push live notifications to connected clients.
- **Digital Inspections**: Reusable checklist templates, scheduled/in-progress/completed/overdue tracking, save-draft progress, mandatory remarks on `Fail`, and image evidence uploads.
- **Issue & Defect Management**: Report issues standalone or from inspections, assign personnel, track severity (`Low`–`Critical`) and status (`Open`–`Closed`), highlight critical/overdue items, attach photos, and audit every change in `issue_history`.
- **Reports & Analytics**: Daily, Weekly, Monthly, Failed Inspection, Issue Summary, Monitoring History, and Inspector Performance reports with interactive Recharts visualizations plus **PDF** (ReportLab) and **CSV** exports.
- **Interactive Location Map**: Leaflet geographic facility map colored by live asset monitoring health.

---

## Technologies Used

- **Frontend**: React 18, Vite 5, Tailwind CSS 3, React Router v6, Recharts, Lucide React, Leaflet, Socket.IO Client, Axios, Vitest + React Testing Library
- **Backend**: Python 3.12, Flask 3, Flask-REST API Blueprints, Flask-SocketIO + `simple-websocket`, Flask-JWT-Extended, Flask-SQLAlchemy, Flask-Migrate (Alembic), Flask-CORS, ReportLab, Gunicorn, Pytest
- **Database**: PostgreSQL 16 (14 core normalized tables + `token_blocklist` & `system_settings`)
- **Deployment**: Vercel (Frontend SPA), Render / Railway / Docker (Persistent Flask-SocketIO Backend + Managed PostgreSQL)

---

## Demo Login Credentials

| Role | Email | Username | Password |
| :--- | :--- | :--- | :--- |
| **ADMIN** | `admin@smartmonitor.io` | `admin` | `Admin@123` |
| **INSPECTOR** | `inspector1@smartmonitor.io` | `inspector1` | `Inspector@123` |
| **INSPECTOR** | `inspector2@smartmonitor.io` | `inspector2` | `Inspector@123` |
| **VIEWER** | `viewer@smartmonitor.io` | `viewer` | `Viewer@123` |

---

## Project Folder Structure

```text
Smart real-time monitoring and inspection app/
├── backend/
│   ├── app/
│   │   ├── auth/            # RBAC decorators & current-user resolution
│   │   ├── models/          # 14 normalized PostgreSQL tables + TokenBlocklist + SystemSetting
│   │   ├── routes/          # Flask REST API blueprints & Swagger /api/docs
│   │   ├── services/        # Simulator, alerts, ReportLab PDF/CSV, uploads, seeding
│   │   ├── sockets/         # Flask-SocketIO connection & live event handlers
│   │   ├── config.py
│   │   └── extensions.py
│   ├── migrations/          # Alembic / Flask-Migrate database migrations
│   ├── tests/               # pytest automated test suite
│   ├── Dockerfile
│   ├── Procfile
│   ├── pytest.ini
│   ├── requirements.txt
│   ├── run.py
│   └── wsgi.py
├── frontend/
│   ├── src/
│   │   ├── components/      # Reusable UI badges, modals, stat cards, Leaflet map
│   │   ├── context/         # AuthContext & SocketContext
│   │   ├── layouts/         # Responsive dark-navy sidebar & top navbar
│   │   ├── pages/           # All 11+ application pages
│   │   ├── services/        # Axios JWT client
│   │   └── tests/           # Vitest + React Testing Library workflow tests
│   ├── .env.example
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   └── vercel.json
├── docs/
│   └── screenshots/         # Application UI screenshots
├── .env.example
├── .gitignore
├── docker-compose.yml
├── render.yaml
├── vercel.json
└── README.md
```

---

## Environment Variable Configuration

### Root / Backend (`.env`, copied from `.env.example`)
| Variable | Description | Example |
| :--- | :--- | :--- |
| `FLASK_ENV` | `development`, `testing`, or `production` | `production` |
| `SECRET_KEY` | Flask signing key | Strong random 64-char hex |
| `JWT_SECRET_KEY` | JWT signing key | Strong random 64-char hex |
| `DATABASE_URL` | PostgreSQL connection string (`postgres://` or `postgresql+psycopg2://`) | `postgresql+psycopg2://user:pass@host:5432/smart_monitoring_db` |
| `TEST_DATABASE_URL` | PostgreSQL test DB connection string | `postgresql+psycopg2://user:pass@localhost:5432/smart_monitoring_test_db` |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins | `https://your-app.vercel.app,http://localhost:5173` |
| `ENABLE_SENSOR_SIMULATOR` | Enable DEMO/SIMULATED readings (`true`/`false`) | `true` |
| `SIMULATOR_INTERVAL_SECONDS` | Simulator cycle interval in seconds (`>=2`) | `5` |
| `IOT_INGEST_API_KEY` | API key for `POST /api/monitoring/ingest` | Strong random hex |

### Frontend (`frontend/.env` or Vercel Environment Variables)
| Variable | Description | Example |
| :--- | :--- | :--- |
| `VITE_API_BASE_URL` | Backend REST API base URL | `https://your-backend.onrender.com/api` |
| `VITE_SOCKET_URL` | Backend Socket.IO origin | `https://your-backend.onrender.com` |

---

## Installation & Database Setup (PostgreSQL)

1. Ensure Python 3.11+, Node.js 20+, and PostgreSQL 16+ are installed.
2. Create the application and test databases in PostgreSQL:
   ```sql
   CREATE DATABASE smart_monitoring_db;
   CREATE DATABASE smart_monitoring_test_db;
   ```
3. Copy `.env.example` to `.env` and fill in `DATABASE_URL`, `TEST_DATABASE_URL`, `SECRET_KEY`, and `JWT_SECRET_KEY`.
4. Install backend dependencies, run migrations, and seed demo data:
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\activate
   pip install -r requirements.txt
   $env:FLASK_APP = "run.py"
   flask db upgrade
   flask seed
   ```
5. Install frontend dependencies:
   ```powershell
   cd frontend
   npm install
   ```

---

## Local Development Instructions

### 1. Start Backend (`http://localhost:5000`)
```powershell
cd backend
.\.venv\Scripts\activate
python run.py
```
Interactive Swagger UI API docs are available at `http://localhost:5000/api/docs`.

### 2. Start Frontend (`http://localhost:5173`)
```powershell
cd frontend
npm run dev
```
Vite dev server proxies `/api` and `/socket.io` cleanly during local development.

---

## Automated Testing

### Backend (`pytest`)
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

### Frontend (`vitest` & production build)
```powershell
cd frontend
npm test
npm run build
```

---

## Production Deployment (Vercel Full-Stack + Cloud PostgreSQL)

Both the React/Vite frontend and the Flask REST API backend are configured for **Vercel** via `vercel.json` and `api/index.py`:
- **Frontend SPA**: Built from `frontend/` into `frontend/dist` with SPA route rewrites (`/(.*) -> /index.html`).
- **Backend API (`/api/*`)**: Served via Python Serverless Function (`api/index.py` + root `requirements.txt`).
- **Serverless Adaptations**:
  - **File Uploads**: Automatically switches to PostgreSQL `stored_files` (`FILE_STORAGE_MODE=database`) on Vercel since serverless disks are ephemeral.
  - **Live Telemetry**: Automatically switches to 5-second HTTP Auto-Sync polling (`SocketContext.jsx`) and inline simulation advancement (`GET /api/monitoring/live`) since Vercel Serverless Functions do not support persistent WebSockets.
  - **Cold-Start Init**: `api/index.py` ensures tables exist and seeds demo accounts automatically on an empty cloud PostgreSQL database.

### Vercel Environment Variables
Configure these in **Vercel Project Settings -> Environment Variables**:
- `DATABASE_URL`: Cloud PostgreSQL connection string (e.g., Neon, Supabase, or Vercel Postgres)
- `SECRET_KEY`: Random 64-char hex string
- `JWT_SECRET_KEY`: Random 64-char hex string
- `IOT_INGEST_API_KEY`: Random API key for IoT ingestion
- `CORS_ORIGINS`: `https://<your-vercel-domain>.vercel.app`
- `ENABLE_SENSOR_SIMULATOR`: `true`
- `SIMULATOR_INTERVAL_SECONDS`: `5`
- `FILE_STORAGE_MODE`: `database`

*(For persistent Socket.IO WebSockets instead of HTTP polling, `render.yaml`, `backend/Procfile`, and `docker-compose.yml` are also included.)*

---

## Screenshots

| Login & Demo Roles | Operations Dashboard |
| :---: | :---: |
| ![Login Page](docs/screenshots/screenshot_login.png) | ![Dashboard](docs/screenshots/screenshot_dashboard.png) |

| Live Monitoring (DEMO / SIMULATED DATA) | Inspection Checklist & Evidence |
| :---: | :---: |
| ![Live Monitoring](docs/screenshots/screenshot_monitoring.png) | ![Inspection Details](docs/screenshots/screenshot_inspection.png) |

| Issue & Defect Management | Reports & Analytics |
| :---: | :---: |
| ![Issue Management](docs/screenshots/screenshot_issues.png) | ![Reports & Analytics](docs/screenshots/screenshot_reports.png) |

| Locations & Interactive Map |
| :---: |
| ![Locations & Assets](docs/screenshots/screenshot_locations.png) |

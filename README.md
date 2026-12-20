# AirQ Predict

Full-stack AQI monitoring and 5-day forecasting dashboard built with a **Next.js frontend (`frontend/`)** and a **Flask API backend (`app.py`, `backend/`)**.

## Architecture

- `frontend/`: Next.js App Router + TypeScript UI (proxying `/api/*` to the Flask backend via `next.config.ts`)
- `backend/`: Modular Flask API (`config`, `routes`, `services`, `openweather`, `aqi`, `model`, `cache`, `rate_limit`, `schemas`)
- Flask runs as **API-only** (`/api/*`, `/healthz`)
- **Data sources**:
  - Geocoding, live current AQI, and metro city weather/AQI via OpenWeatherMap
  - 365-day hourly pollutant history via a single Open-Meteo Air Quality API request (with concurrent OpenWeather batch fallback)
- **Forecasting model**: Inverse-MAE weighted ensemble (`RandomForestRegressor`, `GradientBoostingRegressor`, `ExtraTreesRegressor`, `Ridge`) evaluated with chronological holdout validation

## API Endpoints

- `POST /api/predict` — Returns 365-day AQI history (`full_history`), recent 11-day summary (`history`), 5-day forecast (`predictions`), `model_metrics`, and `data_quality`
- `GET /api/metro-cities` — Live AQI, temperature, and humidity snapshot for 8 Indian metro cities
- `GET /healthz` — Service health check

## Environment Variables

Set backend variables in your shell, deployment environment, or a local `.env` file in the repository root (`.env.example` lists all options; existing shell/platform environment variables take precedence).

Required:
- `OPENWEATHER_API_KEY` — Used for city geocoding and live OpenWeather metro/current data

Optional settings (defaults in `backend/config.py` / `.env.example`):
- `CORS_ALLOWED_ORIGINS` (comma-separated, e.g. `https://your-app.vercel.app`)
- `RATE_LIMIT_PER_MINUTE` (default `30`)
- `OPENWEATHER_TIMEOUT_SECONDS` (default `12`)
- `MIN_OBSERVED_DAYS` (default `30`), `AQI_HISTORY_DAYS` (default `365`), `AQI_HISTORY_BATCH_DAYS` (default `30`)
- `GEOCODE_CACHE_TTL_SECONDS`, `HISTORY_CACHE_TTL_SECONDS`, `PREDICTION_CACHE_TTL_SECONDS`, `METRO_CACHE_TTL_SECONDS`
- `FLASK_HOST`, `FLASK_PORT`, `FLASK_DEBUG`
- `NEXT_PUBLIC_BACKEND_URL` (frontend rewrite target, default `http://localhost:5000`)

## Local Development

### Windows One-Click Launchers

- `start-app.bat` — Starts both Flask (`:5000`) and Next.js (`:3000`)
- `start-backend-only.bat` — Starts Flask only
- `start-frontend-only.bat` — Starts Next.js only

### Manual Setup

#### Backend

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Backend runs on `http://localhost:5000` by default.

#### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on `http://localhost:3000`.

## Deployment Notes (Vercel + Backend)

- Deploy `frontend/` to Vercel and set `NEXT_PUBLIC_BACKEND_URL` to your deployed Flask API URL (e.g., Render/Railway/Fly) so `/api/*` rewrites reach the backend.
- Deploy the root Python app (`gunicorn app:app --bind 0.0.0.0:$PORT`) with `OPENWEATHER_API_KEY` and `CORS_ALLOWED_ORIGINS` configured for your frontend origin.

## Testing and Verification

### Frontend

```bash
cd frontend
npm run lint
npm run typecheck
npm run build
```

### Backend

```bash
python -m compileall backend app.py
python -m unittest discover -s tests -p 'test_*.py'
```

## CI

GitHub Actions workflow (`.github/workflows/ci.yml`) runs:
- Frontend install, lint, typecheck, and production build
- Backend compile check, unit tests, and `pip-audit` vulnerability scan

## Guidance Disclaimer

Health suggestions in the UI are general informational guidance and not a substitute for professional medical advice.

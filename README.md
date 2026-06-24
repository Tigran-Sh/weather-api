# Weather API

An asynchronous FastAPI service that fetches weather from OpenWeatherMap, stores
each response as JSON, logs every lookup, and caches results for 5 minutes.

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/weather?city=London` | Current weather for one city |
| GET | `/forecast?city=London&days=3` | Daily forecast (1–5 days, default 3) |
| GET | `/weather/batch?cities=London,Paris,Tokyo` | Multiple cities at once |

## Run locally (Docker)

1. Create your `.env` and add an OpenWeatherMap API key:

```bash
cp .env.example .env
# edit .env → OPENWEATHER_API_KEY=your_key
```

2. Start the stack (API + Redis):

```bash
make up   # or: docker compose up --build
```

3. Open the interactive Swagger docs: **http://localhost:8000/docs**

Or call it directly:

```bash
curl "http://localhost:8000/weather?city=London"
```

## Tests & linting

```bash
make install   # pip install -r requirements.txt
make test      # pytest
make lint      # flake8
```

Tests mock the provider and use an in-memory cache, so they need no network,
API key, or Redis. CI runs them on every push (`.github/workflows/ci.yml`).

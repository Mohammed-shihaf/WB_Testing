## Build stage one (containers)

This milestone ships **multi-stage Docker images** for:

| Layer | Dockerfile | Purpose |
| ----- | ----------- | ------- |
| **Backend API** | [`Dockerfile`](Dockerfile) | Stage 1 installs Python deps into a builder; Stage 2 copies site-packages + `src/` into a slim runtime (`uvicorn` on `:8080`). |
| **Frontend SPA** | [`frontend/Dockerfile`](frontend/Dockerfile) | Stage 1 `npm install` + `vite build`; Stage 2 **`nginx`** serves static assets and **reverse-proxies** `/api`, `/health`, `/docs`, `/openapi.json` → `api:8080`. |

### Local Compose (recommended)

From this directory:

```powershell
docker compose build
docker compose up -d
# UI → http://localhost  |  Direct API → http://localhost:8080
docker compose logs -f api
```

Compose wires **`WB_REDIS_URL=redis://redis:6379/0`** and optional **`WB_CORS_ALLOW_ORIGINS`** for split-origin dev (`docker compose.yml` mirrors typical staging defaults).

### CI

[`.github/workflows/build-stage-one.yml`](.github/workflows/build-stage-one.yml) runs `docker/build-push-action` **without push** for both artefacts and auto-detects whether the repo root is **`whitebox-metrics-lab`** or a **monorepo** containing `whitebox-metrics-lab/`.

### Frontend dev server (hot reload)

```powershell
cd frontend
npm install
npm run dev
# Proxies JSON calls to localhost:8080 — start `whitebox-api` + Redis first.
```


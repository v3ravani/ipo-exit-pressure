# Deployment Guide (Free-Tier Architecture)

This project separates stateless UI rendering (**Vercel** / **Next.js 15**) from econometric estimation and counterfactual simulation (**Render** / **Fly.io** / **Railway** + **FastAPI**).

## 1. Backend API Deployment (Render Free Web Service / Docker)

- Build Command: `pip install -e ./backend` (or build from `deploy/Dockerfile.backend`)
- Start Command: `uvicorn ipo_research.api.main:app --host 0.0.0.0 --port $PORT`
- Health Check Path: `/api/health`
- Environment Variables:
  - `DATABASE_URL`: PostgreSQL connection string (e.g., Neon/Supabase free tier) or local persistent SQLite (`sqlite:///./data/processed/ipo_research.db`)
  - `CORS_ORIGINS`: Comma-separated allowed frontend origins (e.g., `https://ipo-exit-pressure.vercel.app`)
- Initial Data Populate (when provisioning an empty Postgres or ephemeral SQLite volume):
  - `python -m ipo_research.ingestion.pipeline && python -m ipo_research.analysis.runner`

## 2. Frontend Deployment (Vercel Hobby / Free Tier)

- Root Directory: `frontend`
- Framework Preset: `Next.js` (`frontend/vercel.json`)
- Environment Variables:
  - `NEXT_PUBLIC_API_URL`: Public URL of the deployed FastAPI backend (e.g., `https://ipo-exit-pressure-api.onrender.com`)
  - Optional: `INTERNAL_API_URL`: Server-side API URL if different from browser URL

## 3. Post-Deploy Verification Checklist

1. `GET <API_URL>/api/health` returns `{"status": "ok", "featured_companies": 20}`.
2. Open live Vercel URL across `/`, `/universe`, `/companies/TATATECH`, `/simulation-lab`, `/methodology`, `/sources`, and `/paper`.
3. Execute a Simulation Lab scenario and verify `GET <API_URL>/api/simulations/<run_id>` reproduces identical terminal prices and 90% bootstrap bands.

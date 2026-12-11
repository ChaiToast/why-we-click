# AGENTS.md — Multi-Agent Workspace Guide

## Project Overview
**Beast Industries GTM & Distribution Reverse-Engineering Engine** (`mrbeast-gtm-engine`): an end-to-end data pipeline, analytical engine, FastAPI backend, and Next.js research web application dissecting MrBeast's Go-To-Market strategies across his YouTube catalog and Beast Industries ventures.

## Folder Structure
- `scraper/` — Resumable Python ingestion pipelines (`youtube_ingest.py`, `ventures_ingest.py`, `db.py`)
- `data/` — Raw yt-dlp metadata/VTT dumps (`data/raw/`), seed venture registry (`data/ventures_seed.json`), SQLite archive (`data/gtm_archive.db`), and vector store (`data/chroma_db/`)
- `analysis/` — Integration detection (`detect_placements.py`), rolling RPI velocity normalizer (`velocity_metrics.py`), GTM timeline & case study generator (`gtm_playbooks.py`)
- `backend/` — FastAPI server (`backend/main.py`, `backend/models.py`)
- `frontend/` — Next.js App Router + TypeScript + Tailwind CSS application
- `docs/` — Schema (`docs/schema.md`) and architecture (`docs/architecture.md`)

## Environment & Commands
### Python (3.12 via `uv`)
```bash
# Run scraper (initial 30-video sample)
.venv/bin/python scraper/youtube_ingest.py --channel @MrBeast --limit 30
.venv/bin/python scraper/ventures_ingest.py

# Run analysis pipeline
.venv/bin/python analysis/detect_placements.py
.venv/bin/python analysis/velocity_metrics.py
.venv/bin/python analysis/gtm_playbooks.py

# Start FastAPI backend (port 8000)
.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev -- --port 3000
```

## Database Schemas
See [docs/schema.md](docs/schema.md) for full column definitions for `videos`, `transcript_segments`, `ingest_checkpoints`, `ventures`, `venture_milestones`, `integrations`, `video_metrics`, and `gtm_playbooks`, plus ChromaDB `transcript_chunks`.

## Current Build Status & Handoff Notes
- Check `STATUS.md` at the repo root for live build status, verified sample counts, and scaling instructions (e.g. full-catalog ingestion without `--limit`, optional LLM-assisted refinement, production deployment).

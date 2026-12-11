# CLAUDE.md — Production Refactoring & Scaling Handoff

Welcome to `mrbeast-gtm-engine`. This file mirrors `AGENTS.md` with explicit guidance for Claude Code refactoring, scaling, and productionization.

## Architecture Summary
- **Storage:** SQLite (`data/gtm_archive.db`) + ChromaDB (`data/chroma_db/`)
- **Ingestion:** `scraper/youtube_ingest.py` (yt-dlp + VTT/JSON3 parser + UTM link extractor + checkpointing) and `scraper/ventures_ingest.py` (`httpx` + `trafilatura` + `data/ventures_seed.json`)
- **Analysis:** `analysis/detect_placements.py`, `analysis/velocity_metrics.py`, `analysis/gtm_playbooks.py`
- **API:** `backend/main.py` (FastAPI on `:8000`)
- **UI:** `frontend/` (Next.js App Router + Tailwind on `:3000`; product name "Why We Click": `/` game, `/field-guide`, `/data` dashboard; bright indigo theme, Bricolage Grotesque + Source Sans 3)

## Key Commands
```bash
# Full-catalog ingestion (after testing with --limit 30)
.venv/bin/python scraper/youtube_ingest.py --channel @MrBeast --limit 0
.venv/bin/python scraper/youtube_ingest.py --channel @MrBeastGaming --limit 100
.venv/bin/python scraper/youtube_ingest.py --channel @BeastReacts --limit 100
.venv/bin/python scraper/youtube_ingest.py --channel @BeastPhilanthropy --limit 100

# Re-run full analysis + vector indexing
.venv/bin/python analysis/detect_placements.py
.venv/bin/python analysis/velocity_metrics.py
.venv/bin/python analysis/gtm_playbooks.py

# Run API + Frontend
.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000
cd frontend && npm run build && npm run start
```

## Database & Vector Store
Refer to `docs/schema.md`. All ingestion scripts are idempotent and checkpointed via `ingest_checkpoints`.

## Production Refactoring Checklist (See `STATUS.md` for current state)
1. Scale `youtube_ingest.py` across the full `@MrBeast` catalog (`--limit 0`) and secondary channels.
2. Optionally wire an LLM classifier (e.g., Anthropic/Gemini) into `analysis/detect_placements.py` (`--llm-assist`) for nuanced native-ad boundary detection and hook classification.
3. Add automated pytest suite for parser, RPI math, and FastAPI endpoints.
4. Containerize `backend/` and `frontend/` or deploy with persistent volume for `data/gtm_archive.db` and `data/chroma_db/`.

# Architecture: Beast Industries GTM & Distribution Reverse-Engineering Engine

## System Data Flow
1. **Ingestion (`scraper/`)**
   - `youtube_ingest.py` uses `yt-dlp` with rate-limiting and exponential backoff to pull metadata + VTT/JSON3 subtitles into `data/raw/`, parses outbound links & UTM parameters, normalizes subtitles into `transcript_segments`, and checkpoints progress in `ingest_checkpoints`.
   - `ventures_ingest.py` loads `data/ventures_seed.json`, fetches external articles/press releases via `httpx` + `trafilatura` (with fallback to curated seed milestones if external sites block/timeout), and writes dated milestones to `venture_milestones`.
2. **Analysis (`analysis/`)**
   - `detect_placements.py` runs deterministic + contextual pattern rules across titles, chapters, description URLs, and timestamped transcript windows to classify integrations (`pre_roll_hook`, `mid_roll_native`, `challenge_centerpiece`, `end_screen_cta`, `description_only`) and populates `integrations` plus ChromaDB `transcript_chunks`.
   - `velocity_metrics.py` computes a rolling-window Relative Performance Index (RPI) over the surrounding 10 uploads (`view_count / rolling_median_views`) and engagement RPI, answering whether self-owned product videos underperform or outperform pure entertainment uploads.
   - `gtm_playbooks.py` aligns video integration timelines with `venture_milestones` and generates structured case studies + GTM playbooks in `gtm_playbooks` and `data/gtm_case_studies.json`.
3. **API (`backend/`)**
   - FastAPI (`backend/main.py`) serves typed JSON endpoints (`/api/overview`, `/api/videos`, `/api/videos/{video_id}`, `/api/ventures`, `/api/ventures/{slug}`, `/api/playbooks`, `/api/search`) over `gtm_archive.db` and `chroma_db/`.
4. **Web UI (`frontend/`)**
   - Next.js App Router + TypeScript + Tailwind CSS with an archival editorial & technical research aesthetic:
     - `/` — Macro Matrix & RPI vs. Upload Date scatter/timeline chart
     - `/ventures` — Portfolio Teardowns & milestone correlation timelines
     - `/teardowns/[video_id]` — Frame-by-frame transcript anatomy, hook teardown, link audit
     - `/playbooks` — Repeatable GTM patterns & unit economics case studies

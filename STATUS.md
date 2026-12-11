# Build Status & Next Steps (`mrbeast-gtm-engine`)

**Last Verified:** 2026-12-10
**Workspace:** repository root

## Update: Field Guide, game and claim fixes
- Site renamed **Why We Click**. `/` is the "Which one won?" game, `/field-guide` is new, the old macro matrix moved to `/data`.
- Two false Quidd matches excluded. `detect_placements.py` now reports **209** integrations. The per-class figures below predate this; see `data/velocity_summary.json`.
- Removed the causal claim about pre-roll ads (7 videos, confounded) and corrected a cost-per-view figure that was about 1000x too low.
- Chroma index not rebuilt after the exclusion (only entity tags on two videos differ).

## Verified Full-Catalog Pipeline Snapshot (`@MrBeast`)
- **YouTube Ingestion (`scraper/youtube_ingest.py`):**
  - `@MrBeast`: **808 / 808** uploads ingested (`failed=0`, SQLite checkpointed), totaling **58.45B** aggregate views.
  - **753 / 808** videos have timestamped VTT transcripts (**336 / 353** from 2017–2026); remaining older 2012–2015 gaming uploads gracefully retained metadata/descriptions when `timedtext` returned HTTP 429.
- **Venture & Milestone Ingestion (`scraper/ventures_ingest.py`):**
  - `32` tracked entities (`12` owned/partnered/acquired Beast Industries ventures + `20` third-party sponsors).
  - `35` dated milestones ingested from `data/ventures_seed.json` and live `httpx` + `trafilatura` scraping (`15` live web-extracted milestones).
- **GTM Analysis (`analysis/`):**
  - `detect_placements.py`: **227** clean integrations classified across 808 videos + **14,568** timestamped transcript chunks indexed in ChromaDB (`data/chroma_db/`).
    - Top owned entities: `shopmrbeast` (33), `feastables` (32), `beast_games` (23), `team_trees` (12), `beast_lab` (7), `team_water` (7).
    - Top sponsors: `quidd` (16), `shopify` (12), `samsung` (9), `whatnot` (8), `starbucks` (4).
  - `velocity_metrics.py`: Rolling 10-upload Relative Performance Index (`rpi_views`, `rpi_engagement`, `composite_rpi`) computed for all 808 videos:
    - `owned_venture` (`N=72`): `1.215x` avg RPI (`0.980x` median)
    - `paid_sponsor` (`N=54`): `1.246x` avg RPI (`1.086x` median)
    - `hybrid` (`N=27`): `1.191x` avg RPI (`0.869x` median)
    - `zero_ads` (`N=655`): `3.237x` avg RPI (`1.000x` median; average skewed by 2014–2016 breakout outliers)
    - `centerpiece_owned` (`N=5`): `0.791x` avg RPI (`0.682x` median, `1.026x` composite RPI)
  - `gtm_playbooks.py`: Generated `12` venture case studies and `4` GTM playbooks exported to SQLite and `data/gtm_case_studies.json`.
- **Backend & Frontend:**
  - FastAPI (`http://127.0.0.1:8000`) and Next.js (`http://localhost:3000`) both running and verified against the 808-video dataset.

## Next Steps (UX Polish & Optional Expansion)
1. **Layout & UX Iteration (`frontend/`):**
   - Add pagination / virtualized rows to the `/` Catalog Telemetry table (`808` rows currently render client-side).
   - Add year-range / era zoom controls (`2012–2016 Gaming`, `2017–2021 Scale`, `2022–2026 Beast Industries`) on `RpiScatterChart` so the 808-node scatter plot is crisp and easy to explore without early-era outlier compression.
   - Add optional secondary-channel ingestion (`@MrBeastGaming`, `@BeastReacts`, `@BeastPhilanthropy`) and a channel filter toggle in `/`.
2. **Production Hardening:**
   - Add `pytest` suite for VTT overlap deduplication, UTM extraction, rolling 10-upload RPI math, and FastAPI endpoint contracts.
   - Add server-side pagination (`offset`/`limit`) on `GET /api/videos`.

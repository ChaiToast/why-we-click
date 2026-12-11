# Database & Vector Store Schema (`data/gtm_archive.db` + `data/chroma_db/`)

## SQLite Tables (`data/gtm_archive.db`)

### 1. `videos`
Stores YouTube catalog metadata and parsed description outbound links.
- `video_id` (TEXT, PK): YouTube 11-char ID
- `channel` (TEXT): Target handle (`@MrBeast`, `@MrBeastGaming`, etc.)
- `title` (TEXT): Video title
- `upload_date` (TEXT): ISO date `YYYY-MM-DD`
- `duration` (INTEGER): Duration in seconds
- `view_count`, `like_count`, `comment_count` (INTEGER)
- `description` (TEXT): Raw description text
- `tags_json`, `chapters_json` (TEXT): JSON arrays
- `thumbnail_url` (TEXT)
- `outbound_links_json` (TEXT): Parsed URLs with UTM parameters (`utm_source`, `utm_medium`, `utm_campaign`, `utm_content`), affiliate hints, and inferred entity
- `has_transcript` (INTEGER): 1 if transcript segments exist
- `ingested_at` (TEXT): UTC ISO timestamp

### 2. `transcript_segments`
Clean, deduplicated timestamped speech segments extracted from VTT/JSON3 subtitles.
- `id` (INTEGER, PK)
- `video_id` (TEXT, FK -> `videos.video_id`)
- `segment_idx` (INTEGER)
- `start_sec` (REAL)
- `end_sec` (REAL)
- `text` (TEXT)

### 3. `ingest_checkpoints`
Resumable ingestion state to prevent duplicate downloads after crashes or rate limits.
- `source` (TEXT, PK part 1): `youtube` | `ventures`
- `item_key` (TEXT, PK part 2): `<channel>:<video_id>` | `<entity>:<url>`
- `status` (TEXT): `completed` | `failed` | `skipped`
- `attempts` (INTEGER)
- `last_error` (TEXT)
- `updated_at` (TEXT)

### 4. `ventures`
Entity registry seeded from `data/ventures_seed.json`.
- `slug` (TEXT, PK)
- `name` (TEXT)
- `category` (TEXT): `cpg` | `media_software` | `fintech_telecom` | `philanthropy` | `sponsor`
- `ownership_type` (TEXT): `owned` | `partnership` | `acquisition` | `third_party_sponsor`
- `launch_date` (TEXT)
- `status` (TEXT)
- `summary` (TEXT)
- `key_metrics_json`, `keywords_json`, `domains_json` (TEXT)

### 5. `venture_milestones`
External chronological business, retail, financial, and user milestones.
- `id` (INTEGER, PK)
- `date` (TEXT): `YYYY-MM-DD`
- `entity` (TEXT): Venture slug
- `event_type` (TEXT): `launch` | `retail_expansion` | `relaunch` | `acquisition` | `streaming_record` | `funding` | `partnership` | `milestone`
- `reported_metric` (TEXT)
- `source_url` (TEXT)
- `summary` (TEXT)
- `raw_excerpt` (TEXT)
- `scraped_at` (TEXT)

### 6. `integrations`
Detected brand/product placements inside videos.
- `id` (INTEGER, PK)
- `video_id` (TEXT, FK -> `videos.video_id`)
- `entity_slug`, `entity_name` (TEXT)
- `ownership_type` (TEXT): `owned` | `third_party_sponsor`
- `placement_format` (TEXT): `pre_roll_hook` | `mid_roll_native` | `challenge_centerpiece` | `end_screen_cta` | `description_only`
- `start_sec`, `end_sec`, `pct_runtime`, `airtime_sec` (REAL)
- `confidence` (REAL)
- `detection_source` (TEXT)
- `evidence_text`, `hook_notes` (TEXT)

### 7. `video_metrics`
Normalized performance metrics per video.
- `video_id` (TEXT, PK, FK -> `videos.video_id`)
- `rolling_median_views`, `rolling_median_like_ratio` (REAL)
- `like_to_view_ratio` (REAL)
- `rpi_views`, `rpi_engagement`, `composite_rpi` (REAL)
- `monetization_class` (TEXT): `owned_venture` | `paid_sponsor` | `hybrid` | `zero_ads`
- `integration_count` (INTEGER)
- `primary_venture_slug`, `primary_placement_format` (TEXT)

### 8. `gtm_playbooks`
Synthesized unit-economics case studies & repeatable GTM mechanics.
- `slug` (TEXT, PK)
- `title` (TEXT)
- `pattern_type` (TEXT)
- `summary` (TEXT)
- `mechanics_json`, `unit_economics_json`, `examples_json` (TEXT)
- `updated_at` (TEXT)

## ChromaDB (`data/chroma_db/`)
- Collection: `transcript_chunks`
- Chunked timestamped transcript windows (grouped into ~30–45s or 3–5 segment windows for semantic recall) with metadata: `video_id`, `title`, `upload_date`, `start_sec`, `end_sec`, `channel`, `monetization_class`, `entities`.

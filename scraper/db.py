"""Shared SQLite database schema and connection utilities."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
DB_PATH = DATA_DIR / "gtm_archive.db"
CHROMA_DIR = DATA_DIR / "chroma_db"
SEED_PATH = DATA_DIR / "ventures_seed.json"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = get_connection(db_path)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS videos (
            video_id TEXT PRIMARY KEY,
            channel TEXT NOT NULL,
            title TEXT NOT NULL,
            upload_date TEXT,
            duration INTEGER,
            view_count INTEGER,
            like_count INTEGER,
            comment_count INTEGER,
            description TEXT,
            tags_json TEXT,
            chapters_json TEXT,
            thumbnail_url TEXT,
            outbound_links_json TEXT,
            has_transcript INTEGER DEFAULT 0,
            ingested_at TEXT
        );

        CREATE TABLE IF NOT EXISTS transcript_segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id TEXT NOT NULL REFERENCES videos(video_id) ON DELETE CASCADE,
            segment_idx INTEGER NOT NULL,
            start_sec REAL NOT NULL,
            end_sec REAL NOT NULL,
            text TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_transcript_video ON transcript_segments(video_id, segment_idx);

        CREATE TABLE IF NOT EXISTS ingest_checkpoints (
            source TEXT NOT NULL,
            item_key TEXT NOT NULL,
            status TEXT NOT NULL,
            attempts INTEGER DEFAULT 1,
            last_error TEXT,
            updated_at TEXT,
            PRIMARY KEY (source, item_key)
        );

        CREATE TABLE IF NOT EXISTS ventures (
            slug TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            ownership_type TEXT NOT NULL,
            launch_date TEXT,
            status TEXT,
            summary TEXT,
            key_metrics_json TEXT,
            keywords_json TEXT,
            domains_json TEXT
        );

        CREATE TABLE IF NOT EXISTS venture_milestones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            entity TEXT NOT NULL,
            event_type TEXT NOT NULL,
            reported_metric TEXT,
            source_url TEXT,
            summary TEXT NOT NULL,
            raw_excerpt TEXT,
            scraped_at TEXT,
            UNIQUE(entity, date, source_url, summary)
        );
        CREATE INDEX IF NOT EXISTS idx_milestones_entity ON venture_milestones(entity, date);

        CREATE TABLE IF NOT EXISTS integrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id TEXT NOT NULL REFERENCES videos(video_id) ON DELETE CASCADE,
            entity_slug TEXT NOT NULL,
            entity_name TEXT NOT NULL,
            ownership_type TEXT NOT NULL,
            placement_format TEXT NOT NULL,
            start_sec REAL,
            end_sec REAL,
            pct_runtime REAL,
            airtime_sec REAL,
            confidence REAL,
            detection_source TEXT,
            evidence_text TEXT,
            hook_notes TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_integrations_video ON integrations(video_id);
        CREATE INDEX IF NOT EXISTS idx_integrations_entity ON integrations(entity_slug);

        CREATE TABLE IF NOT EXISTS video_metrics (
            video_id TEXT PRIMARY KEY REFERENCES videos(video_id) ON DELETE CASCADE,
            rolling_median_views REAL,
            rolling_median_like_ratio REAL,
            like_to_view_ratio REAL,
            rpi_views REAL,
            rpi_engagement REAL,
            composite_rpi REAL,
            monetization_class TEXT,
            integration_count INTEGER DEFAULT 0,
            primary_venture_slug TEXT,
            primary_placement_format TEXT
        );

        CREATE TABLE IF NOT EXISTS gtm_playbooks (
            slug TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            pattern_type TEXT NOT NULL,
            summary TEXT NOT NULL,
            mechanics_json TEXT,
            unit_economics_json TEXT,
            examples_json TEXT,
            updated_at TEXT
        );
        """
    )
    conn.commit()
    return conn


def get_checkpoint(conn: sqlite3.Connection, source: str, item_key: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM ingest_checkpoints WHERE source = ? AND item_key = ?",
        (source, item_key),
    ).fetchone()


def upsert_checkpoint(
    conn: sqlite3.Connection,
    source: str,
    item_key: str,
    status: str,
    last_error: str | None = None,
) -> None:
    existing = get_checkpoint(conn, source, item_key)
    attempts = (existing["attempts"] + 1) if existing else 1
    conn.execute(
        """
        INSERT INTO ingest_checkpoints (source, item_key, status, attempts, last_error, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(source, item_key) DO UPDATE SET
            status = excluded.status,
            attempts = ?,
            last_error = excluded.last_error,
            updated_at = excluded.updated_at
        """,
        (source, item_key, status, attempts, last_error, utc_now_iso(), attempts),
    )
    conn.commit()


def json_dumps(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False)

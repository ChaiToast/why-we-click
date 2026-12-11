"""Venture registry loader and external business/financial milestone scraper."""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from pathlib import Path
from typing import Any

import httpx
import trafilatura

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scraper.db import (
    SEED_PATH,
    get_checkpoint,
    init_db,
    json_dumps,
    upsert_checkpoint,
    utc_now_iso,
)

DATE_HINT_RE = re.compile(
    r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+20\d{2}|20\d{2}-\d{2}-\d{2})\b",
    re.I,
)
METRIC_RE = re.compile(
    r"(\$[\d.,]+\s*(?:million|billion|M|B|K)?|[\d.,]+\s*(?:million|billion)\s*(?:views|viewers|users|bars|trees|pounds|lbs|locations|stores|doors))",
    re.I,
)

MONTH_MAP = {
    "jan": "01",
    "feb": "02",
    "mar": "03",
    "apr": "04",
    "may": "05",
    "jun": "06",
    "jul": "07",
    "aug": "08",
    "sep": "09",
    "oct": "10",
    "nov": "11",
    "dec": "12",
}


def normalize_date_str(raw: str) -> str | None:
    if re.match(r"^20\d{2}-\d{2}-\d{2}$", raw):
        return raw
    m = re.match(r"^([A-Za-z]+)\s+(\d{1,2}),?\s+(20\d{2})$", raw.strip())
    if m:
        mon = MONTH_MAP.get(m.group(1)[:3].lower())
        if mon:
            return f"{m.group(3)}-{mon}-{int(m.group(2)):02d}"
    return None


def classify_event_type(sentence: str) -> str:
    s = sentence.lower()
    if "acquir" in s or "bought" in s:
        return "acquisition"
    if "relaunch" in s or "reformulat" in s:
        return "relaunch"
    if "walmart" in s or "target" in s or "7-eleven" in s or "retail" in s or "stores" in s or "locations" in s:
        return "retail_expansion"
    if "lawsuit" in s or "sued" in s or "terminat" in s:
        return "controversy"
    if "prime video" in s or "most-watched" in s or "viewers" in s or "renewed" in s:
        return "streaming_record"
    if "launch" in s or "founded" in s or "debut" in s or "premiered" in s:
        return "launch"
    if "partner" in s or "deal" in s:
        return "partnership"
    return "milestone"


def fetch_url_text(url: str, max_retries: int = 3) -> str | None:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        )
    }
    delay = 1.5
    for attempt in range(1, max_retries + 1):
        try:
            with httpx.Client(timeout=15.0, follow_redirects=True, headers=headers) as client:
                resp = client.get(url)
            if resp.status_code == 200 and resp.text:
                extracted = trafilatura.extract(resp.text, include_comments=False, include_tables=True)
                return extracted
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < max_retries:
                time.sleep(delay + random.uniform(0.2, 0.8))
                delay *= 2.0
                continue
            return None
        except Exception:
            if attempt < max_retries:
                time.sleep(delay)
                delay *= 2.0
            else:
                return None
    return None


def extract_milestones_from_text(
    entity_slug: str,
    keywords: list[str],
    source_url: str,
    text: str,
    max_items: int = 6,
) -> list[dict[str, Any]]:
    sentences = re.split(r"(?<=[.!?])\s+", text)
    results: list[dict[str, Any]] = []
    seen_summaries: set[str] = set()
    kw_lower = [k.lower() for k in keywords]

    for sent in sentences:
        clean = re.sub(r"\s+", " ", sent).strip()
        if len(clean) < 40 or len(clean) > 400:
            continue
        date_m = DATE_HINT_RE.search(clean)
        metric_m = METRIC_RE.search(clean)
        if not (date_m and (metric_m or any(k in clean.lower() for k in kw_lower))):
            continue
        norm_date = normalize_date_str(date_m.group(1))
        if not norm_date:
            continue
        if clean[:80] in seen_summaries:
            continue
        seen_summaries.add(clean[:80])
        results.append(
            {
                "date": norm_date,
                "entity": entity_slug,
                "event_type": classify_event_type(clean),
                "reported_metric": metric_m.group(1) if metric_m else None,
                "source_url": source_url,
                "summary": clean,
                "raw_excerpt": clean,
            }
        )
        if len(results) >= max_items:
            break
    return results


def upsert_venture(conn, venture: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO ventures (
            slug, name, category, ownership_type, launch_date,
            status, summary, key_metrics_json, keywords_json, domains_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(slug) DO UPDATE SET
            name = excluded.name,
            category = excluded.category,
            ownership_type = excluded.ownership_type,
            launch_date = excluded.launch_date,
            status = excluded.status,
            summary = excluded.summary,
            key_metrics_json = excluded.key_metrics_json,
            keywords_json = excluded.keywords_json,
            domains_json = excluded.domains_json
        """,
        (
            venture["slug"],
            venture["name"],
            venture["category"],
            venture["ownership_type"],
            venture.get("launch_date"),
            venture.get("status"),
            venture.get("summary"),
            json_dumps(venture.get("key_metrics", {})),
            json_dumps(venture.get("keywords", [])),
            json_dumps(venture.get("domains", [])),
        ),
    )


def insert_milestone(conn, ms: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT OR IGNORE INTO venture_milestones (
            date, entity, event_type, reported_metric, source_url,
            summary, raw_excerpt, scraped_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ms.get("date"),
            ms["entity"],
            ms.get("event_type", "milestone"),
            ms.get("reported_metric"),
            ms.get("source_url"),
            ms["summary"],
            ms.get("raw_excerpt"),
            utc_now_iso(),
        ),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest Beast Industries venture registry and external milestones.")
    parser.add_argument("--force", action="store_true", help="Re-scrape external URLs ignoring checkpoints.")
    parser.add_argument("--skip-web", action="store_true", help="Load seed registry & seed milestones without HTTP fetches.")
    args = parser.parse_args()

    seed = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    conn = init_db()

    # Load ventures + external sponsors into ventures table
    for v in seed.get("ventures", []):
        upsert_venture(conn, v)
        for ms in v.get("seed_milestones", []):
            insert_milestone(
                conn,
                {
                    "date": ms["date"],
                    "entity": v["slug"],
                    "event_type": ms["event_type"],
                    "reported_metric": ms.get("reported_metric"),
                    "source_url": ms.get("source_url"),
                    "summary": ms["summary"],
                    "raw_excerpt": ms["summary"],
                },
            )

    for sp in seed.get("external_sponsors", []):
        upsert_venture(
            conn,
            {
                "slug": sp["slug"],
                "name": sp["name"],
                "category": "sponsor",
                "ownership_type": "third_party_sponsor",
                "launch_date": None,
                "status": "External Sponsor",
                "summary": f"Third-party brand integration tracked across MrBeast uploads ({sp['name']}).",
                "key_metrics": {},
                "keywords": sp.get("keywords", []),
                "domains": sp.get("domains", []),
            },
        )
    conn.commit()

    scraped_count = 0
    if not args.skip_web:
        for v in seed.get("ventures", []):
            slug = v["slug"]
            for url in v.get("source_urls", []):
                ckpt_key = f"{slug}:{url}"
                if not args.force:
                    ckpt = get_checkpoint(conn, "ventures", ckpt_key)
                    if ckpt and ckpt["status"] == "completed":
                        continue
                text = fetch_url_text(url)
                if text:
                    extracted = extract_milestones_from_text(slug, v.get("keywords", [v["name"]]), url, text)
                    for ms in extracted:
                        insert_milestone(conn, ms)
                    conn.commit()
                    upsert_checkpoint(conn, "ventures", ckpt_key, "completed")
                    scraped_count += len(extracted)
                    print(f"[ventures_ingest] {slug} <- {url} ({len(extracted)} milestones extracted)")
                else:
                    upsert_checkpoint(conn, "ventures", ckpt_key, "failed", "Empty or blocked HTTP response")
                    print(f"[ventures_ingest] {slug} <- {url} (no extractable text; retained seed milestones)")
                time.sleep(0.6)

    total_v = conn.execute("SELECT COUNT(*) FROM ventures").fetchone()[0]
    total_m = conn.execute("SELECT COUNT(*) FROM venture_milestones").fetchone()[0]
    print(f"[ventures_ingest] Complete. ventures={total_v}, milestones={total_m} (web_extracted={scraped_count})")


if __name__ == "__main__":
    main()

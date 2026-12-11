"""Resumable YouTube catalog and transcript ingestion pipeline using yt-dlp."""

from __future__ import annotations

import argparse
import html
import json
import os
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import yt_dlp

# Ensure repo root is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scraper.db import (
    RAW_DIR,
    SEED_PATH,
    get_checkpoint,
    init_db,
    json_dumps,
    upsert_checkpoint,
    utc_now_iso,
)

URL_RE = re.compile(r"https?://[^\s<>\"'\)\]]+")
VTT_TIMESTAMP_RE = re.compile(
    r"(?:(\d{1,2}):)?(\d{2}):(\d{2})[.,](\d{3})\s*-->\s*(?:(\d{1,2}):)?(\d{2}):(\d{2})[.,](\d{3})"
)
TAG_RE = re.compile(r"<[^>]+>")


def load_domain_entity_map() -> dict[str, str]:
    if not SEED_PATH.exists():
        return {}
    seed = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    mapping: dict[str, str] = {}
    for item in seed.get("ventures", []) + seed.get("external_sponsors", []):
        slug = item["slug"]
        for dom in item.get("domains", []):
            mapping[dom.lower().lstrip("www.")] = slug
    return mapping


def parse_outbound_links(description: str, domain_map: dict[str, str]) -> list[dict[str, Any]]:
    if not description:
        return []
    seen: set[str] = set()
    links: list[dict[str, Any]] = []
    for raw_url in URL_RE.findall(description):
        url = raw_url.rstrip(".,;:!?")
        if url in seen:
            continue
        seen.add(url)
        parsed = urlparse(url)
        domain = parsed.netloc.lower().lstrip("www.")
        qs = parse_qs(parsed.query)
        utms = {
            k: v[0]
            for k, v in qs.items()
            if k.lower().startswith("utm_") or k.lower() in {"ref", "aff", "affiliate", "promo", "code", "c"}
        }
        inferred_entity = None
        for known_dom, slug in domain_map.items():
            if known_dom in domain:
                inferred_entity = slug
                break
        if not inferred_entity and ("mrbeast" in url.lower() or "beast" in domain):
            if "feastables" in url.lower():
                inferred_entity = "feastables"
            elif "shopmrbeast" in domain or "mrbeast.store" in domain:
                inferred_entity = "shopmrbeast"
        links.append(
            {
                "url": url,
                "domain": domain,
                "path": parsed.path,
                "utm_params": utms,
                "is_affiliate_or_utm": bool(utms) or any(
                    tok in domain for tok in ("bit.ly", "geni.us", "onelink.me", "linktr.ee", "amzn.to", "go.link")
                ),
                "inferred_entity": inferred_entity,
            }
        )
    return links


def normalize_upload_date(raw_date: str | None) -> str | None:
    if not raw_date:
        return None
    digits = re.sub(r"\D", "", raw_date)
    if len(digits) == 8:
        return f"{digits[:4]}-{digits[4:6]}-{digits[6:8]}"
    return raw_date


def _ts_to_seconds(h: str | None, m: str, s: str, ms: str) -> float:
    hours = int(h) if h else 0
    return round(hours * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0, 3)


def parse_vtt_file(vtt_path: Path) -> list[dict[str, Any]]:
    """Parse VTT subtitles and collapse YouTube auto-caption rolling overlaps cleanly."""
    content = vtt_path.read_text(encoding="utf-8", errors="replace")
    lines = content.splitlines()
    raw_cues: list[tuple[float, float, str]] = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        m = VTT_TIMESTAMP_RE.match(line)
        if m:
            start = _ts_to_seconds(m.group(1), m.group(2), m.group(3), m.group(4))
            end = _ts_to_seconds(m.group(5), m.group(6), m.group(7), m.group(8))
            i += 1
            text_lines: list[str] = []
            while i < len(lines) and lines[i].strip() != "":
                cleaned = TAG_RE.sub("", lines[i])
                cleaned = html.unescape(cleaned).strip()
                if cleaned and not cleaned.startswith("Kind:") and not cleaned.startswith("Language:"):
                    text_lines.append(cleaned)
                i += 1
            joined = " ".join(text_lines).strip()
            joined = re.sub(r"\s+", " ", joined)
            if joined:
                raw_cues.append((start, end, joined))
        else:
            i += 1

    deduped: list[dict[str, Any]] = []
    for start, end, text in raw_cues:
        if end - start < 0.08 and deduped and text in deduped[-1]["text"]:
            continue
        if deduped:
            prev = deduped[-1]
            if text == prev["text"]:
                prev["end_sec"] = max(prev["end_sec"], end)
                continue
            if text.startswith(prev["text"]) and len(text) > len(prev["text"]):
                prev["text"] = text
                prev["end_sec"] = max(prev["end_sec"], end)
                continue
            prev_words = prev["text"].split()
            curr_words = text.split()
            overlap = 0
            max_ov = min(len(prev_words), len(curr_words))
            for k in range(max_ov, 0, -1):
                if prev_words[-k:] == curr_words[:k]:
                    overlap = k
                    break
            if overlap > 0:
                remainder = " ".join(curr_words[overlap:]).strip()
                if not remainder:
                    prev["end_sec"] = max(prev["end_sec"], end)
                    continue
                text = remainder
        deduped.append({"start_sec": start, "end_sec": end, "text": text})
    return deduped


def parse_json3_file(json3_path: Path) -> list[dict[str, Any]]:
    data = json.loads(json3_path.read_text(encoding="utf-8", errors="replace"))
    segments: list[dict[str, Any]] = []
    for ev in data.get("events", []):
        segs = ev.get("segs")
        if not segs:
            continue
        text = "".join(s.get("utf8", "") for s in segs).replace("\n", " ").strip()
        text = re.sub(r"\s+", " ", html.unescape(text))
        if not text:
            continue
        start = round(ev.get("tStartMs", 0) / 1000.0, 3)
        dur = ev.get("dDurationMs", 2000) / 1000.0
        segments.append({"start_sec": start, "end_sec": round(start + dur, 3), "text": text})
    return segments


def _base_ydl_opts() -> dict[str, Any]:
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "ignoreerrors": False,
    }
    if os.environ.get("SSL_CERT_FILE"):
        opts["compat_opts"] = ["no-certifi"]
    return opts


def list_channel_video_ids(channel_handle: str, limit: int) -> list[str]:
    handle = channel_handle if channel_handle.startswith("@") else f"@{channel_handle}"
    url = f"https://www.youtube.com/{handle}/videos"
    opts = {
        **_base_ydl_opts(),
        "extract_flat": "in_playlist",
    }
    if limit > 0:
        opts["playlistend"] = limit
    print(f"[youtube_ingest] Fetching playlist entries from {url} (limit={limit or 'ALL'})...")
    with yt_dlp.YoutubeDL(opts) as ydl:
        payload = ydl.extract_info(url, download=False)
    entries = (payload or {}).get("entries") or []
    ids = [e["id"] for e in entries if e and e.get("id")]
    return ids[:limit] if limit > 0 else ids


def extract_video_with_backoff(video_id: str, max_retries: int = 4) -> dict[str, Any]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    video_url = f"https://www.youtube.com/watch?v={video_id}"
    opts = {
        **_base_ydl_opts(),
        "skip_download": True,
        "writeinfojson": True,
        "writeautomaticsub": True,
        "writesubtitles": True,
        "subtitleslangs": ["en", "en-US", "en-orig"],
        "subtitlesformat": "vtt/json3/best",
        "outtmpl": str(RAW_DIR / f"{video_id}.%(ext)s"),
    }

    delay = 2.0
    last_exc: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(video_url, download=True)
            if info:
                return info
        except Exception as exc:
            last_exc = exc
            msg = str(exc).lower()
            transient = any(
                tok in msg
                for tok in ("429", "too many requests", "timed out", "temporarily unavailable", "503", "connection reset", "subtitles")
            )
            if attempt == max_retries or not transient:
                break
            sleep_s = delay + random.uniform(0.3, 1.5)
            time.sleep(sleep_s)
            delay *= 2.0

    # Fallback: metadata only without subtitle download (e.g., if timedtext rate-limited)
    info_path = RAW_DIR / f"{video_id}.info.json"
    if info_path.exists():
        return json.loads(info_path.read_text(encoding="utf-8"))

    meta_opts = {
        **_base_ydl_opts(),
        "skip_download": True,
        "writeinfojson": True,
        "outtmpl": str(RAW_DIR / f"{video_id}.%(ext)s"),
    }
    try:
        with yt_dlp.YoutubeDL(meta_opts) as ydl:
            info = ydl.extract_info(video_url, download=False)
        if info:
            info_path.write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
            return info
    except Exception as exc:
        last_exc = exc

    raise RuntimeError(f"Extraction failed for {video_id}: {last_exc}")


def ingest_single_video(
    video_id: str,
    channel_handle: str,
    domain_map: dict[str, str],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    info = extract_video_with_backoff(video_id)

    segments: list[dict[str, Any]] = []
    sub_candidates = sorted(RAW_DIR.glob(f"{video_id}*.vtt"))
    if sub_candidates:
        segments = parse_vtt_file(sub_candidates[0])
    else:
        json3_candidates = sorted(RAW_DIR.glob(f"{video_id}*.json3"))
        if json3_candidates:
            segments = parse_json3_file(json3_candidates[0])

    description = info.get("description") or ""
    outbound_links = parse_outbound_links(description, domain_map)
    chapters = [
        {
            "title": c.get("title"),
            "start_time": c.get("start_time"),
            "end_time": c.get("end_time"),
        }
        for c in (info.get("chapters") or [])
    ]

    record = {
        "video_id": video_id,
        "channel": channel_handle,
        "title": info.get("title") or "",
        "upload_date": normalize_upload_date(info.get("upload_date")),
        "duration": int(info.get("duration") or 0),
        "view_count": int(info.get("view_count") or 0),
        "like_count": int(info.get("like_count") or 0),
        "comment_count": int(info.get("comment_count") or 0),
        "description": description,
        "tags_json": json_dumps(info.get("tags") or []),
        "chapters_json": json_dumps(chapters),
        "thumbnail_url": info.get("thumbnail") or f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
        "outbound_links_json": json_dumps(outbound_links),
        "has_transcript": 1 if segments else 0,
        "ingested_at": utc_now_iso(),
    }
    return record, segments


def save_video_to_db(conn, record: dict[str, Any], segments: list[dict[str, Any]]) -> None:
    conn.execute(
        """
        INSERT INTO videos (
            video_id, channel, title, upload_date, duration,
            view_count, like_count, comment_count, description,
            tags_json, chapters_json, thumbnail_url, outbound_links_json,
            has_transcript, ingested_at
        ) VALUES (
            :video_id, :channel, :title, :upload_date, :duration,
            :view_count, :like_count, :comment_count, :description,
            :tags_json, :chapters_json, :thumbnail_url, :outbound_links_json,
            :has_transcript, :ingested_at
        )
        ON CONFLICT(video_id) DO UPDATE SET
            title = excluded.title,
            upload_date = excluded.upload_date,
            duration = excluded.duration,
            view_count = excluded.view_count,
            like_count = excluded.like_count,
            comment_count = excluded.comment_count,
            description = excluded.description,
            tags_json = excluded.tags_json,
            chapters_json = excluded.chapters_json,
            thumbnail_url = excluded.thumbnail_url,
            outbound_links_json = excluded.outbound_links_json,
            has_transcript = excluded.has_transcript,
            ingested_at = excluded.ingested_at
        """,
        record,
    )
    conn.execute("DELETE FROM transcript_segments WHERE video_id = ?", (record["video_id"],))
    if segments:
        conn.executemany(
            """
            INSERT INTO transcript_segments (video_id, segment_idx, start_sec, end_sec, text)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (record["video_id"], idx, seg["start_sec"], seg["end_sec"], seg["text"])
                for idx, seg in enumerate(segments)
            ],
        )
    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Resumable YouTube catalog & transcript scraper.")
    parser.add_argument(
        "--channel",
        action="append",
        help="YouTube channel handle(s), e.g. @MrBeast @MrBeastGaming. Defaults to @MrBeast.",
    )
    parser.add_argument(
        "--all-channels",
        action="store_true",
        help="Ingest @MrBeast, @MrBeastGaming, @BeastReacts, and @BeastPhilanthropy.",
    )
    parser.add_argument("--limit", type=int, default=30, help="Max videos per channel (0 for full catalog).")
    parser.add_argument("--sleep", type=float, default=0.3, help="Seconds to sleep between per-worker fetches.")
    parser.add_argument("--workers", type=int, default=4, help="Concurrent yt-dlp workers (default 4).")
    parser.add_argument("--force", action="store_true", help="Re-ingest even if checkpointed as completed.")
    args = parser.parse_args()

    channels = (
        ["@MrBeast", "@MrBeastGaming", "@BeastReacts", "@BeastPhilanthropy"]
        if args.all_channels
        else (args.channel or ["@MrBeast"])
    )

    conn = init_db()
    domain_map = load_domain_entity_map()

    total_ok = 0
    total_skipped = 0
    total_err = 0

    for ch in channels:
        handle = ch if ch.startswith("@") else f"@{ch}"
        video_ids = list_channel_video_ids(handle, args.limit)
        print(f"[youtube_ingest] {handle}: discovered {len(video_ids)} videos.", flush=True)

        pending: list[tuple[int, str]] = []
        for idx, vid in enumerate(video_ids, start=1):
            ckpt_key = f"{handle}:{vid}"
            if not args.force:
                ckpt = get_checkpoint(conn, "youtube", ckpt_key)
                if ckpt and ckpt["status"] == "completed":
                    total_skipped += 1
                    continue
            pending.append((idx, vid))

        print(f"[youtube_ingest] {handle}: {len(pending)} pending ({total_skipped} already checkpointed).", flush=True)

        def worker(item: tuple[int, str]) -> tuple[int, str, str, Any]:
            idx, vid = item
            if args.sleep > 0:
                time.sleep(random.uniform(0.05, args.sleep))
            try:
                record, segments = ingest_single_video(vid, handle, domain_map)
                return (idx, vid, "ok", (record, segments))
            except Exception as exc:
                return (idx, vid, "err", str(exc))

        completed_now = 0
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
            futures = [pool.submit(worker, item) for item in pending]
            for fut in as_completed(futures):
                idx, vid, status, payload = fut.result()
                ckpt_key = f"{handle}:{vid}"
                completed_now += 1
                if status == "ok":
                    record, segments = payload
                    save_video_to_db(conn, record, segments)
                    upsert_checkpoint(conn, "youtube", ckpt_key, "completed")
                    total_ok += 1
                    if completed_now <= 10 or completed_now % 25 == 0 or completed_now == len(pending):
                        print(
                            f"  [{completed_now}/{len(pending)} #{idx}] {vid} | "
                            f"{record['upload_date']} | {record['view_count']:,} views | "
                            f"{len(segments)} segs | {record['title'][:50]}",
                            flush=True,
                        )
                else:
                    upsert_checkpoint(conn, "youtube", ckpt_key, "failed", str(payload)[:500])
                    total_err += 1
                    print(f"  [{completed_now}/{len(pending)} #{idx}] {vid} FAILED: {payload}", file=sys.stderr, flush=True)

    print(f"[youtube_ingest] Done. ingested={total_ok}, skipped_checkpoint={total_skipped}, failed={total_err}")


if __name__ == "__main__":
    main()

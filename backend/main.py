"""FastAPI server exposing structured GTM metrics, lab telemetry, archive ledger, and search."""

from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import chromadb
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.models import (
    OverviewResponse,
    SearchHit,
    VentureDetail,
    VentureSummary,
    VideoDetail,
    VideoSummary,
)
from backend.psychology import router as psychology_router
from scraper.db import CHROMA_DIR, DB_PATH, ROOT_DIR, get_connection

KITS_DIR = ROOT_DIR / "frontend" / "public" / "kits"

ERA_RANGES = {
    "2012-2016": ("2012-01-01", "2016-12-31", "2012–2016 Early Gaming"),
    "2017-2019": ("2017-01-01", "2019-12-31", "2017–2019 Viral Stunts"),
    "2020-2021": ("2020-01-01", "2021-12-31", "2020–2021 Scale & Burger"),
    "2022-2023": ("2022-01-01", "2023-12-31", "2022–2023 Feastables & Retail"),
    "2024-2026": ("2024-01-01", "2026-12-31", "2024–2026 Beast Industries"),
}

app = FastAPI(
    title="Beast Industries GTM & Distribution Reverse-Engineering API",
    version="0.2.0",
    description="Structured GTM telemetry, placement classification, RPI velocity normalization, interactive lab datasets, and semantic transcript search.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _get_chroma_collection():
    if not CHROMA_DIR.exists():
        return None
    try:
        client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        return client.get_collection("transcript_chunks")
    except Exception:
        return None


def _build_video_summary(row: Any, integrations: list[dict[str, Any]]) -> VideoSummary:
    return VideoSummary(
        video_id=row["video_id"],
        channel=row["channel"],
        title=row["title"],
        upload_date=row["upload_date"],
        duration=row["duration"] or 0,
        view_count=row["view_count"] or 0,
        like_count=row["like_count"] or 0,
        comment_count=row["comment_count"] or 0,
        thumbnail_url=row["thumbnail_url"],
        has_transcript=bool(row["has_transcript"]),
        rolling_median_views=row["rolling_median_views"],
        like_to_view_ratio=row["like_to_view_ratio"],
        rpi_views=row["rpi_views"],
        rpi_engagement=row["rpi_engagement"],
        composite_rpi=row["composite_rpi"],
        monetization_class=row["monetization_class"] or "zero_ads",
        integration_count=row["integration_count"] or len(integrations),
        primary_venture_slug=row["primary_venture_slug"],
        primary_placement_format=row["primary_placement_format"],
        integrations=integrations,
    )


app.include_router(psychology_router)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "db_exists": DB_PATH.exists(), "chroma_exists": CHROMA_DIR.exists()}


@app.get("/api/overview", response_model=OverviewResponse)
def get_overview() -> OverviewResponse:
    conn = get_connection()
    try:
        video_rows = conn.execute(
            """
            SELECT v.*, vm.rolling_median_views, vm.like_to_view_ratio,
                   vm.rpi_views, vm.rpi_engagement, vm.composite_rpi,
                   vm.monetization_class, vm.integration_count,
                   vm.primary_venture_slug, vm.primary_placement_format
            FROM videos v
            LEFT JOIN video_metrics vm ON v.video_id = vm.video_id
            ORDER BY COALESCE(v.upload_date, '0000-00-00') ASC
            """
        ).fetchall()

        int_rows = [dict(r) for r in conn.execute("SELECT * FROM integrations").fetchall()]
        ints_by_vid: dict[str, list[dict[str, Any]]] = {}
        entity_counts: dict[str, dict[str, Any]] = {}
        for ir in int_rows:
            ints_by_vid.setdefault(ir["video_id"], []).append(ir)
            slug = ir["entity_slug"]
            if slug not in entity_counts:
                entity_counts[slug] = {
                    "slug": slug,
                    "name": ir["entity_name"],
                    "ownership_type": ir["ownership_type"],
                    "video_ids": set(),
                    "integrations": 0,
                }
            entity_counts[slug]["video_ids"].add(ir["video_id"])
            entity_counts[slug]["integrations"] += 1

        timeline_points = [_build_video_summary(r, ints_by_vid.get(r["video_id"], [])) for r in video_rows]

        mon_breakdown: dict[str, int] = {"owned_venture": 0, "paid_sponsor": 0, "hybrid": 0, "zero_ads": 0}
        rpi_groups: dict[str, list[float]] = {"owned_venture": [], "paid_sponsor": [], "hybrid": [], "zero_ads": []}
        centerpiece_rpis: list[float] = []

        for pt in timeline_points:
            cls = pt.monetization_class
            mon_breakdown[cls] = mon_breakdown.get(cls, 0) + 1
            if pt.rpi_views is not None:
                rpi_groups.setdefault(cls, []).append(pt.rpi_views)
                if pt.primary_placement_format == "challenge_centerpiece" and cls in ("owned_venture", "hybrid"):
                    centerpiece_rpis.append(pt.rpi_views)

        rpi_comparison = {
            cls: {
                "count": len(vals),
                "avg_rpi": round(statistics.mean(vals), 3) if vals else None,
                "median_rpi": round(statistics.median(vals), 3) if vals else None,
            }
            for cls, vals in rpi_groups.items()
        }
        rpi_comparison["centerpiece_owned"] = {
            "count": len(centerpiece_rpis),
            "avg_rpi": round(statistics.mean(centerpiece_rpis), 3) if centerpiece_rpis else None,
            "median_rpi": round(statistics.median(centerpiece_rpis), 3) if centerpiece_rpis else None,
        }

        top_entities = sorted(
            [
                {
                    "slug": v["slug"],
                    "name": v["name"],
                    "ownership_type": v["ownership_type"],
                    "video_count": len(v["video_ids"]),
                    "integration_count": v["integrations"],
                }
                for v in entity_counts.values()
            ],
            key=lambda x: (-x["video_count"], x["name"]),
        )

        return OverviewResponse(
            total_videos=len(timeline_points),
            total_views=sum(p.view_count for p in timeline_points),
            total_likes=sum(p.like_count for p in timeline_points),
            videos_with_transcript=sum(1 for p in timeline_points if p.has_transcript),
            total_integrations=len(int_rows),
            monetization_breakdown=mon_breakdown,
            rpi_comparison=rpi_comparison,
            top_entities=top_entities,
            timeline_points=timeline_points,
        )
    finally:
        conn.close()


@app.get("/api/lab")
def get_lab_telemetry() -> dict[str, Any]:
    """Empirical benchmarks powering the 3 Interactive GTM Lab modes on `/`."""
    conn = get_connection()
    try:
        eras_out: list[dict[str, Any]] = []
        for era_key, (start_d, end_d, label) in ERA_RANGES.items():
            rows = conn.execute(
                """
                SELECT v.video_id, v.title, v.upload_date, v.view_count, v.duration,
                       vm.rpi_views, vm.monetization_class, vm.primary_venture_slug
                FROM videos v
                JOIN video_metrics vm ON v.video_id = vm.video_id
                WHERE v.upload_date >= ? AND v.upload_date <= ?
                ORDER BY v.view_count DESC
                """,
                (start_d, end_d),
            ).fetchall()
            classes = {"owned_venture": 0, "paid_sponsor": 0, "hybrid": 0, "zero_ads": 0}
            for r in rows:
                c = r["monetization_class"] or "zero_ads"
                classes[c] = classes.get(c, 0) + 1
            owned_share = round(((classes["owned_venture"] + classes["hybrid"]) / max(len(rows), 1)) * 100, 1)
            sponsor_share = round(((classes["paid_sponsor"] + classes["hybrid"]) / max(len(rows), 1)) * 100, 1)
            ms_rows = conn.execute(
                "SELECT date, entity, event_type, reported_metric, summary FROM venture_milestones WHERE date >= ? AND date <= ? ORDER BY date ASC",
                (start_d, end_d),
            ).fetchall()
            eras_out.append(
                {
                    "key": era_key,
                    "label": label,
                    "start_date": start_d,
                    "end_date": end_d,
                    "video_count": len(rows),
                    "median_views": round(statistics.median(r["view_count"] for r in rows)) if rows else 0,
                    "total_views": sum(r["view_count"] or 0 for r in rows),
                    "median_rpi": round(statistics.median(r["rpi_views"] for r in rows if r["rpi_views"]), 3) if rows else 1.0,
                    "avg_duration_sec": round(statistics.mean(r["duration"] for r in rows if r["duration"])) if rows else 0,
                    "owned_plus_hybrid_pct": owned_share,
                    "sponsor_plus_hybrid_pct": sponsor_share,
                    "classes": classes,
                    "top_videos": [
                        {
                            "video_id": r["video_id"],
                            "title": r["title"],
                            "upload_date": r["upload_date"],
                            "view_count": r["view_count"],
                            "rpi_views": r["rpi_views"],
                            "monetization_class": r["monetization_class"],
                        }
                        for r in rows[:4]
                    ],
                    "milestones": [dict(m) for m in ms_rows[:5]],
                }
            )

        placement_windows: list[dict[str, Any]] = []
        for fmt in ["pre_roll_hook", "mid_roll_native", "challenge_centerpiece", "end_screen_cta", "description_only"]:
            rows = conn.execute(
                """
                SELECT i.*, v.title, v.upload_date, v.view_count, v.duration, vm.rpi_views
                FROM integrations i
                JOIN videos v ON i.video_id = v.video_id
                JOIN video_metrics vm ON i.video_id = vm.video_id
                WHERE i.placement_format = ?
                ORDER BY v.view_count DESC
                """,
                (fmt,),
            ).fetchall()
            rpis = [r["rpi_views"] for r in rows if r["rpi_views"] is not None]
            starts = [r["start_sec"] for r in rows if r["start_sec"] is not None]
            pcts = [r["pct_runtime"] for r in rows if r["pct_runtime"] is not None]
            owned_n = sum(1 for r in rows if r["ownership_type"] == "owned")
            spon_n = sum(1 for r in rows if r["ownership_type"] != "owned")
            placement_windows.append(
                {
                    "placement_format": fmt,
                    "count": len(rows),
                    "owned_count": owned_n,
                    "sponsor_count": spon_n,
                    "median_rpi": round(statistics.median(rpis), 3) if rpis else None,
                    "avg_rpi": round(statistics.mean(rpis), 3) if rpis else None,
                    "median_start_sec": round(statistics.median(starts), 1) if starts else None,
                    "median_pct_runtime": round(statistics.median(pcts), 1) if pcts else None,
                    "examples": [
                        {
                            "video_id": r["video_id"],
                            "title": r["title"],
                            "upload_date": r["upload_date"],
                            "view_count": r["view_count"],
                            "entity_name": r["entity_name"],
                            "ownership_type": r["ownership_type"],
                            "start_sec": r["start_sec"],
                            "pct_runtime": r["pct_runtime"],
                            "rpi_views": r["rpi_views"],
                            "evidence_text": r["evidence_text"],
                        }
                        for r in rows[:6]
                    ],
                }
            )

        annual_mix: list[dict[str, Any]] = []
        for yr in range(2017, 2027):
            yr_str = str(yr)
            rows = conn.execute(
                """
                SELECT vm.monetization_class, COUNT(*) as c
                FROM videos v JOIN video_metrics vm ON v.video_id = vm.video_id
                WHERE substr(v.upload_date, 1, 4) = ?
                GROUP BY vm.monetization_class
                """,
                (yr_str,),
            ).fetchall()
            counts = {"owned_venture": 0, "paid_sponsor": 0, "hybrid": 0, "zero_ads": 0}
            for r in rows:
                counts[r["monetization_class"]] = r["c"]
            total = sum(counts.values())
            annual_mix.append({"year": yr, "total": total, **counts})

        total_links = 0
        utm_links = 0
        dom_counts: dict[str, int] = defaultdict(int)
        for r in conn.execute("SELECT outbound_links_json FROM videos").fetchall():
            for lnk in json.loads(r["outbound_links_json"] or "[]"):
                total_links += 1
                if lnk.get("is_affiliate_or_utm"):
                    utm_links += 1
                dom_counts[lnk.get("domain") or ""] += 1

        return {
            "eras": eras_out,
            "placement_windows": placement_windows,
            "annual_mix": annual_mix,
            "link_audit": {
                "total_links": total_links,
                "utm_affiliate_links": utm_links,
                "top_domains": [
                    {"domain": d, "count": c}
                    for d, c in sorted(dom_counts.items(), key=lambda x: -x[1])[:12]
                    if d
                ],
            },
        }
    finally:
        conn.close()


@app.get("/api/videos", response_model=list[VideoSummary])
def list_videos(
    venture: str | None = Query(default=None),
    placement_format: str | None = Query(default=None),
    monetization_class: str | None = Query(default=None),
    year: str | None = Query(default=None),
    min_rpi: float | None = Query(default=None),
    sort_by: str = Query(default="upload_date", pattern="^(upload_date|view_count|rpi_views|composite_rpi)$"),
    order: str = Query(default="desc", pattern="^(asc|desc)$"),
) -> list[VideoSummary]:
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT v.*, vm.rolling_median_views, vm.like_to_view_ratio,
                   vm.rpi_views, vm.rpi_engagement, vm.composite_rpi,
                   vm.monetization_class, vm.integration_count,
                   vm.primary_venture_slug, vm.primary_placement_format
            FROM videos v
            LEFT JOIN video_metrics vm ON v.video_id = vm.video_id
            """
        ).fetchall()
        int_rows = [dict(r) for r in conn.execute("SELECT * FROM integrations").fetchall()]
        ints_by_vid: dict[str, list[dict[str, Any]]] = {}
        for ir in int_rows:
            ints_by_vid.setdefault(ir["video_id"], []).append(ir)

        items: list[VideoSummary] = []
        for r in rows:
            vid_ints = ints_by_vid.get(r["video_id"], [])
            if venture and not any(i["entity_slug"] == venture for i in vid_ints):
                continue
            if placement_format and not any(i["placement_format"] == placement_format for i in vid_ints):
                continue
            if monetization_class and (r["monetization_class"] or "zero_ads") != monetization_class:
                continue
            if year and not (r["upload_date"] or "").startswith(year):
                continue
            if min_rpi is not None and (r["rpi_views"] or 0.0) < min_rpi:
                continue
            items.append(_build_video_summary(r, vid_ints))

        reverse = order == "desc"
        items.sort(key=lambda x: getattr(x, sort_by) or (0 if sort_by != "upload_date" else ""), reverse=reverse)
        return items
    finally:
        conn.close()


@app.get("/api/archive")
def query_archive(
    q: str = Query(default=""),
    venture: str | None = Query(default=None),
    placement_format: str | None = Query(default=None),
    monetization_class: str | None = Query(default=None),
    era: str | None = Query(default=None),
    hook_arch: str | None = Query(default=None),
    sort_by: str = Query(default="upload_date", pattern="^(upload_date|view_count|rpi_views|duration)$"),
    order: str = Query(default="desc", pattern="^(asc|desc)$"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    """Paginated, multi-faceted ledger across all 808 videos with instant title/transcript filtering."""
    conn = get_connection()
    try:
        matched_transcript_vids: set[str] | None = None
        q_clean = q.strip()
        if q_clean:
            like_q = f"%{q_clean}%"
            t_vids = conn.execute(
                "SELECT DISTINCT video_id FROM transcript_segments WHERE text LIKE ?",
                (like_q,),
            ).fetchall()
            matched_transcript_vids = {r["video_id"] for r in t_vids}

        rows = conn.execute(
            """
            SELECT v.*, vm.rolling_median_views, vm.like_to_view_ratio,
                   vm.rpi_views, vm.rpi_engagement, vm.composite_rpi,
                   vm.monetization_class, vm.integration_count,
                   vm.primary_venture_slug, vm.primary_placement_format
            FROM videos v
            LEFT JOIN video_metrics vm ON v.video_id = vm.video_id
            """
        ).fetchall()
        int_rows = [dict(r) for r in conn.execute("SELECT * FROM integrations").fetchall()]
        ints_by_vid: dict[str, list[dict[str, Any]]] = {}
        for ir in int_rows:
            ints_by_vid.setdefault(ir["video_id"], []).append(ir)

        era_bounds = ERA_RANGES.get(era) if era else None
        q_lower = q_clean.lower()

        filtered: list[VideoSummary] = []
        for r in rows:
            vid = r["video_id"]
            vid_ints = ints_by_vid.get(vid, [])
            if q_clean:
                in_meta = q_lower in (r["title"] or "").lower() or q_lower in (r["description"] or "").lower()
                in_trans = matched_transcript_vids is not None and vid in matched_transcript_vids
                if not (in_meta or in_trans):
                    continue
            if venture and not any(i["entity_slug"] == venture for i in vid_ints):
                continue
            if placement_format and not any(i["placement_format"] == placement_format for i in vid_ints):
                continue
            if monetization_class and (r["monetization_class"] or "zero_ads") != monetization_class:
                continue
            if era_bounds:
                u_date = r["upload_date"] or ""
                if not (era_bounds[0] <= u_date <= era_bounds[1]):
                    continue
            if hook_arch:
                rpi = r["rpi_views"] or 0.0
                dur = r["duration"] or 0
                if hook_arch == "outperformer" and rpi < 1.25:
                    continue
                if hook_arch == "baseline" and not (0.85 <= rpi < 1.25):
                    continue
                if hook_arch == "drag" and rpi >= 0.85:
                    continue
                if hook_arch == "long_form" and dur < 1200:
                    continue
                if hook_arch == "sprint" and dur >= 600:
                    continue
            filtered.append(_build_video_summary(r, vid_ints))

        reverse = order == "desc"
        filtered.sort(key=lambda x: getattr(x, sort_by) or (0 if sort_by != "upload_date" else ""), reverse=reverse)
        total = len(filtered)
        page_items = [item.model_dump() for item in filtered[offset : offset + limit]]
        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "items": page_items,
        }
    finally:
        conn.close()


@app.get("/api/videos/{video_id}", response_model=VideoDetail)
def get_video_detail(video_id: str) -> VideoDetail:
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT v.*, vm.rolling_median_views, vm.like_to_view_ratio,
                   vm.rpi_views, vm.rpi_engagement, vm.composite_rpi,
                   vm.monetization_class, vm.integration_count,
                   vm.primary_venture_slug, vm.primary_placement_format
            FROM videos v
            LEFT JOIN video_metrics vm ON v.video_id = vm.video_id
            WHERE v.video_id = ?
            """,
            (video_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Video '{video_id}' not found")

        ints = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM integrations WHERE video_id = ? ORDER BY COALESCE(start_sec, 999999) ASC",
                (video_id,),
            ).fetchall()
        ]
        transcript = [
            dict(r)
            for r in conn.execute(
                "SELECT segment_idx, start_sec, end_sec, text FROM transcript_segments WHERE video_id = ? ORDER BY segment_idx ASC",
                (video_id,),
            ).fetchall()
        ]
        summary = _build_video_summary(row, ints)
        return VideoDetail(
            **summary.model_dump(),
            description=row["description"] or "",
            tags=json.loads(row["tags_json"] or "[]"),
            chapters=json.loads(row["chapters_json"] or "[]"),
            outbound_links=json.loads(row["outbound_links_json"] or "[]"),
            transcript=transcript,
        )
    finally:
        conn.close()


@app.get("/api/ventures")
def list_ventures(include_sponsors: bool = Query(default=False)) -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        where = "" if include_sponsors else "WHERE ownership_type != 'third_party_sponsor'"
        vent_rows = conn.execute(f"SELECT * FROM ventures {where} ORDER BY launch_date DESC").fetchall()
        int_rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT i.*, v.view_count, vm.rpi_views
                FROM integrations i
                JOIN videos v ON i.video_id = v.video_id
                LEFT JOIN video_metrics vm ON i.video_id = vm.video_id
                """
            ).fetchall()
        ]
        ms_counts = {
            r["entity"]: r["cnt"]
            for r in conn.execute("SELECT entity, COUNT(*) AS cnt FROM venture_milestones GROUP BY entity").fetchall()
        }

        ints_by_ent: dict[str, list[dict[str, Any]]] = {}
        for ir in int_rows:
            ints_by_ent.setdefault(ir["entity_slug"], []).append(ir)

        results: list[dict[str, Any]] = []
        for vr in vent_rows:
            slug = vr["slug"]
            e_ints = ints_by_ent.get(slug, [])
            seen_vids: dict[str, dict[str, Any]] = {}
            fmt_counts: dict[str, int] = {}
            starts: list[float] = []
            pcts: list[float] = []
            for ei in e_ints:
                seen_vids[ei["video_id"]] = ei
                fmt_counts[ei["placement_format"]] = fmt_counts.get(ei["placement_format"], 0) + 1
                if ei.get("start_sec") is not None:
                    starts.append(float(ei["start_sec"]))
                if ei.get("pct_runtime") is not None:
                    pcts.append(float(ei["pct_runtime"]))
            rpis = [v["rpi_views"] for v in seen_vids.values() if v.get("rpi_views") is not None]
            avg_rpi = round(statistics.mean(rpis), 3) if rpis else None
            results.append(
                {
                    **VentureSummary(
                        slug=slug,
                        name=vr["name"],
                        category=vr["category"],
                        ownership_type=vr["ownership_type"],
                        launch_date=vr["launch_date"],
                        status=vr["status"],
                        summary=vr["summary"],
                        key_metrics=json.loads(vr["key_metrics_json"] or "{}"),
                        video_count=len(seen_vids),
                        total_views_exposed=sum(v["view_count"] or 0 for v in seen_vids.values()),
                        avg_rpi_views=avg_rpi,
                        milestone_count=ms_counts.get(slug, 0),
                        placement_formats=fmt_counts,
                    ).model_dump(),
                    "median_rpi_views": round(statistics.median(rpis), 3) if rpis else None,
                    "rpi_delta_vs_baseline": round(statistics.median(rpis) - 1.0, 3) if rpis else None,
                    "avg_start_sec": round(statistics.mean(starts), 1) if starts else None,
                    "avg_pct_runtime": round(statistics.mean(pcts), 1) if pcts else None,
                }
            )
        return results
    finally:
        conn.close()


@app.get("/api/ventures/{slug}", response_model=VentureDetail)
def get_venture_detail(slug: str) -> VentureDetail:
    conn = get_connection()
    try:
        vr = conn.execute("SELECT * FROM ventures WHERE slug = ?", (slug,)).fetchone()
        if not vr:
            raise HTTPException(status_code=404, detail=f"Venture '{slug}' not found")

        milestones = [
            dict(r)
            for r in conn.execute(
                "SELECT id, date, entity, event_type, reported_metric, source_url, summary FROM venture_milestones WHERE entity = ? ORDER BY date ASC",
                (slug,),
            ).fetchall()
        ]
        int_rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT i.*, v.title, v.upload_date, v.view_count, v.duration, v.thumbnail_url,
                       vm.rpi_views, vm.composite_rpi
                FROM integrations i
                JOIN videos v ON i.video_id = v.video_id
                LEFT JOIN video_metrics vm ON i.video_id = vm.video_id
                WHERE i.entity_slug = ?
                ORDER BY COALESCE(v.upload_date, '0000-00-00') ASC
                """,
                (slug,),
            ).fetchall()
        ]
        seen_vids = {r["video_id"]: r for r in int_rows}
        fmt_counts: dict[str, int] = {}
        for r in int_rows:
            fmt_counts[r["placement_format"]] = fmt_counts.get(r["placement_format"], 0) + 1
        rpis = [v["rpi_views"] for v in seen_vids.values() if v.get("rpi_views") is not None]

        return VentureDetail(
            slug=vr["slug"],
            name=vr["name"],
            category=vr["category"],
            ownership_type=vr["ownership_type"],
            launch_date=vr["launch_date"],
            status=vr["status"],
            summary=vr["summary"],
            key_metrics=json.loads(vr["key_metrics_json"] or "{}"),
            video_count=len(seen_vids),
            total_views_exposed=sum(v["view_count"] or 0 for v in seen_vids.values()),
            avg_rpi_views=round(statistics.mean(rpis), 3) if rpis else None,
            milestone_count=len(milestones),
            placement_formats=fmt_counts,
            milestones=milestones,
            integrations=int_rows,
        )
    finally:
        conn.close()


@app.get("/api/playbooks")
def get_playbooks() -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM gtm_playbooks").fetchall()
        return [
            {
                "slug": r["slug"],
                "title": r["title"],
                "pattern_type": r["pattern_type"],
                "summary": r["summary"],
                "mechanics": json.loads(r["mechanics_json"] or "[]"),
                "unit_economics": json.loads(r["unit_economics_json"] or "{}"),
                "examples": json.loads(r["examples_json"] or "[]"),
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]
    finally:
        conn.close()


@app.get("/api/pdf/{slug}")
def download_pdf_kit(slug: str) -> FileResponse:
    safe_slug = "".join(c for c in slug if c.isalnum() or c in ("-", "_"))
    pdf_path = KITS_DIR / f"{safe_slug}.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail=f"PDF kit '{safe_slug}' not generated yet")
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=f"{safe_slug}.pdf",
    )


@app.get("/api/search", response_model=list[SearchHit])
def search_transcripts(
    q: str = Query(..., min_length=1),
    limit: int = Query(default=20, ge=1, le=50),
) -> list[SearchHit]:
    conn = get_connection()
    hits: list[SearchHit] = []
    seen_keys: set[tuple[str, int]] = set()
    try:
        like_q = f"%{q}%"
        kw_rows = conn.execute(
            """
            SELECT ts.video_id, ts.start_sec, ts.end_sec, ts.text,
                   v.title, v.upload_date, v.channel
            FROM transcript_segments ts
            JOIN videos v ON ts.video_id = v.video_id
            WHERE ts.text LIKE ? OR v.title LIKE ?
            ORDER BY v.upload_date DESC, ts.start_sec ASC
            LIMIT ?
            """,
            (like_q, like_q, limit),
        ).fetchall()

        for r in kw_rows:
            bucket = int((r["start_sec"] or 0) // 20)
            key = (r["video_id"], bucket)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            hits.append(
                SearchHit(
                    video_id=r["video_id"],
                    title=r["title"],
                    upload_date=r["upload_date"],
                    channel=r["channel"],
                    start_sec=float(r["start_sec"]),
                    end_sec=float(r["end_sec"]),
                    snippet=r["text"],
                    score=1.0,
                    match_type="keyword",
                    entities=[],
                )
            )

        col = _get_chroma_collection()
        if col is not None and col.count() > 0:
            res = col.query(query_texts=[q], n_results=min(limit, col.count()))
            docs = (res.get("documents") or [[]])[0]
            metas = (res.get("metadatas") or [[]])[0]
            dists = (res.get("distances") or [[]])[0]
            for doc, meta, dist in zip(docs, metas, dists):
                vid = meta.get("video_id", "")
                start_sec = float(meta.get("start_sec", 0.0))
                bucket = int(start_sec // 20)
                key = (vid, bucket)
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                ents = [e for e in (meta.get("entities") or "").split(",") if e]
                hits.append(
                    SearchHit(
                        video_id=vid,
                        title=meta.get("title", ""),
                        upload_date=meta.get("upload_date"),
                        channel=meta.get("channel", "@MrBeast"),
                        start_sec=start_sec,
                        end_sec=float(meta.get("end_sec", 0.0)),
                        snippet=doc[:320],
                        score=round(max(0.0, 1.0 - float(dist)), 3),
                        match_type="semantic",
                        entities=ents,
                    )
                )

        hits.sort(key=lambda h: (0 if h.match_type == "keyword" else 1, -h.score))
        return hits[:limit]
    finally:
        conn.close()

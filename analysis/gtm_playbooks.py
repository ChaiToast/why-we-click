"""Downstream revenue & funnel mapper generating structured GTM case studies and playbooks."""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.redact import strip_spoken_quotes
from scraper.db import DATA_DIR, init_db, json_dumps, utc_now_iso


def build_playbooks() -> dict[str, Any]:
    conn = init_db()
    videos = [
        dict(r)
        for r in conn.execute(
            """
            SELECT v.*, vm.rpi_views, vm.composite_rpi, vm.monetization_class,
                   vm.primary_venture_slug, vm.primary_placement_format
            FROM videos v
            LEFT JOIN video_metrics vm ON v.video_id = vm.video_id
            ORDER BY v.upload_date DESC
            """
        ).fetchall()
    ]
    integrations = [dict(r) for r in conn.execute("SELECT * FROM integrations").fetchall()]
    ventures = [dict(r) for r in conn.execute("SELECT * FROM ventures WHERE ownership_type != 'third_party_sponsor'").fetchall()]
    milestones = [dict(r) for r in conn.execute("SELECT * FROM venture_milestones ORDER BY date ASC").fetchall()]

    video_by_id = {v["video_id"]: v for v in videos}
    ints_by_entity: dict[str, list[dict[str, Any]]] = {}
    for i in integrations:
        ints_by_entity.setdefault(i["entity_slug"], []).append(i)

    ms_by_entity: dict[str, list[dict[str, Any]]] = {}
    for m in milestones:
        ms_by_entity.setdefault(m["entity"], []).append(m)

    # Case studies per core venture
    venture_case_studies: list[dict[str, Any]] = []
    for vent in ventures:
        slug = vent["slug"]
        v_ints = ints_by_entity.get(slug, [])
        v_ms = ms_by_entity.get(slug, [])
        vid_ids = list({i["video_id"] for i in v_ints})
        linked_videos = [video_by_id[vid] for vid in vid_ids if vid in video_by_id]
        rpis = [lv["rpi_views"] for lv in linked_videos if lv.get("rpi_views") is not None]
        total_views = sum(lv["view_count"] or 0 for lv in linked_videos)

        format_dist: dict[str, int] = {}
        for i in v_ints:
            format_dist[i["placement_format"]] = format_dist.get(i["placement_format"], 0) + 1

        venture_case_studies.append(
            {
                "slug": slug,
                "name": vent["name"],
                "category": vent["category"],
                "ownership_type": vent["ownership_type"],
                "launch_date": vent["launch_date"],
                "status": vent["status"],
                "video_integration_count": len(vid_ids),
                "total_views_exposed": total_views,
                "avg_rpi_views": round(statistics.mean(rpis), 3) if rpis else None,
                "placement_formats": format_dist,
                "milestone_count": len(v_ms),
                "key_metrics": json.loads(vent["key_metrics_json"] or "{}"),
                "sample_videos": [
                    {
                        "video_id": lv["video_id"],
                        "title": lv["title"],
                        "upload_date": lv["upload_date"],
                        "view_count": lv["view_count"],
                        "rpi_views": lv.get("rpi_views"),
                    }
                    for lv in linked_videos[:5]
                ],
                "milestones": v_ms,
            }
        )

    # Pick concrete example videos from DB for repeatable GTM playbooks
    pre_roll_examples = [
        {
            "video_id": i["video_id"],
            "title": video_by_id[i["video_id"]]["title"],
            "entity": i["entity_name"],
            "start_sec": i["start_sec"],
            "rpi_views": video_by_id[i["video_id"]].get("rpi_views"),
            "evidence": i["evidence_text"],
        }
        for i in integrations
        if i["placement_format"] == "pre_roll_hook" and i["video_id"] in video_by_id
    ][:4]

    centerpiece_examples = [
        {
            "video_id": i["video_id"],
            "title": video_by_id[i["video_id"]]["title"],
            "entity": i["entity_name"],
            "start_sec": i["start_sec"],
            "rpi_views": video_by_id[i["video_id"]].get("rpi_views"),
            "evidence": i["evidence_text"],
        }
        for i in integrations
        if i["placement_format"] == "challenge_centerpiece" and i["video_id"] in video_by_id
    ][:4]

    mid_roll_examples = [
        {
            "video_id": i["video_id"],
            "title": video_by_id[i["video_id"]]["title"],
            "entity": i["entity_name"],
            "start_sec": i["start_sec"],
            "rpi_views": video_by_id[i["video_id"]].get("rpi_views"),
            "evidence": i["evidence_text"],
        }
        for i in integrations
        if i["placement_format"] == "mid_roll_native" and i["video_id"] in video_by_id
    ][:4]

    owned_videos = [v for v in videos if v.get("monetization_class") in ("owned_venture", "hybrid")]
    sponsor_videos = [v for v in videos if v.get("monetization_class") == "paid_sponsor"]
    zero_ad_videos = [v for v in videos if v.get("monetization_class") == "zero_ads"]

    def median_rpi(vlist: list[dict[str, Any]]) -> float | None:
        vals = [x["rpi_views"] for x in vlist if x.get("rpi_views") is not None]
        return round(statistics.median(vals), 3) if vals else None

    def bench(vlist: list[dict[str, Any]], label: str) -> str:
        return f"{len(vlist)} {label}, median {median_rpi(vlist)}x their neighbours"

    playbooks = [
        {
            "slug": "loss-leader-attention-arbitrage",
            "title": "Spend on the show, earn on the shelf",
            "pattern_type": "Unit economics",
            "summary": (
                "Episodes are widely reported to cost millions. At an assumed $3.5M and the 2024-2026 median "
                "of about 206M views, that is roughly $17 per thousand views, in the range brands pay for "
                "paid social. The difference is that the same audience can be sold the creator's own products."
            ),
            "mechanics": [
                "Estimate cost per thousand views: production cost divided by expected views, times 1,000.",
                "Compare it with what the same money buys in paid media.",
                "Count only sales you can attribute. Retail sales driven by a video are not measured here.",
            ],
            "unit_economics": {
                "assumption": "$3.5M per episode (not from this archive)",
                "own_brand": bench(owned_videos, "own-brand uploads"),
                "sponsored": bench(sponsor_videos, "sponsored uploads"),
                "no_ads": bench(zero_ad_videos, "uploads with no detected ad"),
            },
            "examples": centerpiece_examples or mid_roll_examples[:3],
        },
        {
            "slug": "product-as-plot-integration",
            "title": "Make the product part of the story",
            "pattern_type": "Creative structure",
            "summary": (
                "Some videos use the product as the setting, prize or challenge instead of a separate ad "
                "read. Only a handful of videos qualify, and they differ a lot, so treat this as an idea to "
                "test rather than a proven rule."
            ),
            "mechanics": [
                "Give the product a job in the story: the arena, the prize or the tool.",
                "Keep the title about the stakes, not the launch.",
                "Compare against your own recent videos, not your all-time hits.",
            ],
            "unit_economics": {
                "sample": "4 centerpiece videos: too few to compare reliably",
            },
            "examples": centerpiece_examples,
        },
        {
            "slug": "trope-inversion-hook",
            "title": "State the stakes first",
            "pattern_type": "Openings",
            "summary": (
                "Many videos name the money or survival stake in the first seconds. The archive cannot show "
                "that this raises views, because most of the click decision happens before the video plays."
            ),
            "mechanics": [
                "Open on the same promise the thumbnail and title made.",
                "Tag sponsor links so you can tell which video sent a visitor.",
                "Judge openings with retention data from your own channel. This archive has none.",
            ],
            "unit_economics": {
                "early_ads": "7 videos mention a brand in the first 45 seconds: too few to judge",
            },
            "examples": pre_roll_examples,
        },
        {
            "slug": "internal-tool-to-saas-productization",
            "title": "Turn an internal advantage into a product",
            "pattern_type": "Portfolio expansion",
            "summary": (
                "Viewstats began as the channel's own analytics need, and the Step acquisition adds a banking "
                "product aimed at a young audience. Whether channel reach lowers their customer cost is a "
                "reasonable hypothesis that this archive does not measure."
            ),
            "mechanics": [
                "List the tools your team built for itself that others would pay for.",
                "Buy regulated infrastructure rather than building it from scratch.",
                "Track acquisition cost from owned channels separately from paid ones.",
            ],
            "unit_economics": {
                "not_measured": "Customer acquisition cost and conversion are not in this archive",
            },
            "examples": mid_roll_examples,
        },
    ]

    conn.execute("DELETE FROM gtm_playbooks")
    for pb in playbooks:
        conn.execute(
            """
            INSERT INTO gtm_playbooks (
                slug, title, pattern_type, summary,
                mechanics_json, unit_economics_json, examples_json, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pb["slug"],
                pb["title"],
                pb["pattern_type"],
                pb["summary"],
                json_dumps(pb["mechanics"]),
                json_dumps(pb["unit_economics"]),
                json_dumps(pb["examples"]),
                utc_now_iso(),
            ),
        )
    conn.commit()

    payload = {
        "generated_at": utc_now_iso(),
        "venture_case_studies": venture_case_studies,
        # This file is committed, so it records when a brand was said, not the words.
        "playbooks": [
            {**pb, "examples": [{**ex, "evidence": strip_spoken_quotes(ex["evidence"])} for ex in pb["examples"]]}
            for pb in playbooks
        ],
    }
    (DATA_DIR / "gtm_case_studies.json").write_text(json_dumps(payload), encoding="utf-8")
    print(f"[gtm_playbooks] Generated {len(venture_case_studies)} venture case studies and {len(playbooks)} GTM playbooks.")
    return payload


if __name__ == "__main__":
    build_playbooks()

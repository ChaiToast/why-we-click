"""Performance & view-velocity normalizer computing Relative Performance Index (RPI)."""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scraper.db import DATA_DIR, init_db, json_dumps


def surrounding_window_indices(idx: int, total: int, window_size: int = 10) -> list[int]:
    """Select up to `window_size` surrounding uploads excluding idx itself."""
    if total <= 1:
        return [idx]
    half = window_size // 2
    start = max(0, idx - half)
    end = min(total, idx + half + 1)
    indices = [i for i in range(start, end) if i != idx]
    # Expand left or right if near edges so we still get up to 10 neighbors
    left = start - 1
    right = end
    while len(indices) < window_size and (left >= 0 or right < total):
        if left >= 0:
            indices.append(left)
            left -= 1
        if len(indices) < window_size and right < total:
            indices.append(right)
            right += 1
    return indices or [idx]


def compute_metrics() -> dict[str, Any]:
    conn = init_db()
    videos = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM videos ORDER BY channel ASC, COALESCE(upload_date, '0000-00-00') ASC, video_id ASC"
        ).fetchall()
    ]
    integrations_rows = [dict(r) for r in conn.execute("SELECT * FROM integrations").fetchall()]
    by_video: dict[str, list[dict[str, Any]]] = {}
    for row in integrations_rows:
        by_video.setdefault(row["video_id"], []).append(row)

    # Group by channel for rolling baseline normalization
    by_channel: dict[str, list[dict[str, Any]]] = {}
    for v in videos:
        by_channel.setdefault(v["channel"], []).append(v)

    conn.execute("DELETE FROM video_metrics")
    metric_records: list[dict[str, Any]] = []

    for channel, ch_videos in by_channel.items():
        n = len(ch_videos)
        like_ratios = [
            (v["like_count"] / v["view_count"]) if (v["view_count"] and v["like_count"]) else 0.0
            for v in ch_videos
        ]
        for idx, v in enumerate(ch_videos):
            neighbors = surrounding_window_indices(idx, n, window_size=10)
            neighbor_views = [ch_videos[i]["view_count"] for i in neighbors if (ch_videos[i]["view_count"] or 0) > 0]
            neighbor_likes = [like_ratios[i] for i in neighbors if like_ratios[i] > 0]

            med_views = statistics.median(neighbor_views) if neighbor_views else float(v["view_count"] or 1)
            med_like = statistics.median(neighbor_likes) if neighbor_likes else (like_ratios[idx] or 0.01)

            views = float(v["view_count"] or 0)
            like_ratio = like_ratios[idx]
            rpi_views = round(views / med_views, 3) if med_views > 0 else 1.0
            rpi_eng = round(like_ratio / med_like, 3) if med_like > 0 else 1.0
            composite_rpi = round(0.75 * rpi_views + 0.25 * rpi_eng, 3)

            ints = by_video.get(v["video_id"], [])
            has_owned = any(i["ownership_type"] == "owned" for i in ints)
            has_sponsor = any(i["ownership_type"] == "third_party_sponsor" for i in ints)
            if has_owned and has_sponsor:
                mon_class = "hybrid"
            elif has_owned:
                mon_class = "owned_venture"
            elif has_sponsor:
                mon_class = "paid_sponsor"
            else:
                mon_class = "zero_ads"

            # Primary venture: prioritize challenge_centerpiece, then owned, then highest confidence
            rank_order = {"challenge_centerpiece": 0, "pre_roll_hook": 1, "mid_roll_native": 2, "end_screen_cta": 3, "description_only": 4}
            sorted_ints = sorted(
                ints,
                key=lambda x: (
                    rank_order.get(x["placement_format"], 9),
                    0 if x["ownership_type"] == "owned" else 1,
                    -(x["confidence"] or 0),
                ),
            )
            primary_slug = sorted_ints[0]["entity_slug"] if sorted_ints else None
            primary_fmt = sorted_ints[0]["placement_format"] if sorted_ints else None

            rec = {
                "video_id": v["video_id"],
                "rolling_median_views": round(med_views, 1),
                "rolling_median_like_ratio": round(med_like, 6),
                "like_to_view_ratio": round(like_ratio, 6),
                "rpi_views": rpi_views,
                "rpi_engagement": rpi_eng,
                "composite_rpi": composite_rpi,
                "monetization_class": mon_class,
                "integration_count": len(ints),
                "primary_venture_slug": primary_slug,
                "primary_placement_format": primary_fmt,
            }
            metric_records.append(rec)
            conn.execute(
                """
                INSERT INTO video_metrics (
                    video_id, rolling_median_views, rolling_median_like_ratio,
                    like_to_view_ratio, rpi_views, rpi_engagement, composite_rpi,
                    monetization_class, integration_count, primary_venture_slug,
                    primary_placement_format
                ) VALUES (
                    :video_id, :rolling_median_views, :rolling_median_like_ratio,
                    :like_to_view_ratio, :rpi_views, :rpi_engagement, :composite_rpi,
                    :monetization_class, :integration_count, :primary_venture_slug,
                    :primary_placement_format
                )
                """,
                rec,
            )
    conn.commit()

    # Build empirical comparison summary
    def group_stats(filter_fn) -> dict[str, Any]:
        subset = [m for m in metric_records if filter_fn(m)]
        if not subset:
            return {"count": 0, "avg_rpi_views": None, "median_rpi_views": None, "avg_composite_rpi": None}
        return {
            "count": len(subset),
            "avg_rpi_views": round(statistics.mean(m["rpi_views"] for m in subset), 3),
            "median_rpi_views": round(statistics.median(m["rpi_views"] for m in subset), 3),
            "avg_composite_rpi": round(statistics.mean(m["composite_rpi"] for m in subset), 3),
        }

    summary = {
        "total_videos": len(metric_records),
        "by_monetization_class": {
            cls: group_stats(lambda m, c=cls: m["monetization_class"] == c)
            for cls in ("owned_venture", "paid_sponsor", "hybrid", "zero_ads")
        },
        "centerpiece_owned": group_stats(
            lambda m: m["monetization_class"] in ("owned_venture", "hybrid")
            and m["primary_placement_format"] == "challenge_centerpiece"
        ),
        "pure_entertainment_zero_ads": group_stats(lambda m: m["monetization_class"] == "zero_ads"),
    }
    (DATA_DIR / "velocity_summary.json").write_text(json_dumps(summary), encoding="utf-8")
    print("[velocity_metrics] Empirical RPI Summary:")
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    compute_metrics()

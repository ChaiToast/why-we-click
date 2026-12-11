"""Do the title patterns hold channel by channel? Rules: docs/study_protocol.md."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from analysis.velocity_metrics import surrounding_window_indices
from backend.psychology import (
    FEATURES,
    SETTLE_DAYS,
    START_DATE,
    build_pairs,
    feature_win_rates,
    title_features,
)

DISCOVERY_CHANNELS = {"@mrbeast"}
# +1: predicted to win more than half. -1: less than half. 0: reported only.
PREDICTIONS = {"contrast": 1, "curiosity": 1, "reciprocity": -1, "salience": 0}
MIN_PAIRS = 20
MIN_CHANNELS = 6
MIN_SECONDS = 180
ALPHA = 0.05 / 3


def load_csv(path: Path) -> list[dict[str, Any]]:
    with path.open(newline="", encoding="utf-8") as handle:
        rows = []
        for r in csv.DictReader(handle):
            duration = (r.get("duration_sec") or "").strip()
            if duration and int(float(duration)) < MIN_SECONDS:
                continue
            views = int(float(r["views"] or 0))
            if views <= 0 or not r["upload_date"]:
                continue
            rows.append(
                {
                    "channel": r["channel"].strip(),
                    "video_id": r["video_id"].strip(),
                    "title": r["title"],
                    "upload_date": r["upload_date"].strip(),
                    "views": views,
                }
            )
    return rows


def channel_videos(rows: list[dict[str, Any]], cutoff: str) -> list[dict[str, Any]]:
    """Score each upload against its neighbours, then keep the ones the study counts."""
    ordered = sorted(rows, key=lambda v: (v["upload_date"], v["video_id"]))
    kept = []
    for i, v in enumerate(ordered):
        neighbours = surrounding_window_indices(i, len(ordered))
        median = statistics.median(ordered[j]["views"] for j in neighbours)
        if START_DATE <= v["upload_date"] <= cutoff:
            kept.append(
                {
                    **v,
                    "rpi": round(v["views"] / median, 3),
                    "features": title_features(v["title"]),
                    "thumbnail_url": "-",  # build_pairs asks for one; the study does not use it
                }
            )
    return kept


def tail_probability(agreeing: int, total: int) -> float:
    """Chance of at least this many channels agreeing if each were a coin flip."""
    return sum(math.comb(total, k) for k in range(agreeing, total + 1)) / 2**total


def verdict(shares: list[float], direction: int) -> dict[str, Any]:
    """Judge one prediction from each counting channel's head-to-head win share."""
    n = len(shares)
    if direction == 0:
        return {"channels": n, "agreeing": None, "result": "reported only"}
    # A channel at exactly 50% agrees with neither direction.
    agreeing = sum(1 for s in shares if (s - 0.5) * direction > 0)
    opposing = sum(1 for s in shares if (s - 0.5) * direction < 0)
    if n < MIN_CHANNELS:
        result = "too few to say"
    elif tail_probability(agreeing, n) <= ALPHA:
        result = "holds"
    elif tail_probability(opposing, n) <= ALPHA:
        result = "reverses"
    else:
        result = "not shown"
    return {"channels": n, "agreeing": agreeing, "result": result}


def replicate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"channels": {}, "predictions": {}}
    latest = max(date.fromisoformat(v["upload_date"]) for v in rows)
    cutoff = (latest - timedelta(days=SETTLE_DAYS)).isoformat()

    by_channel: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_channel.setdefault(row["channel"], []).append(row)

    channels = {}
    for name, uploads in sorted(by_channel.items()):
        videos = channel_videos(uploads, cutoff)
        channels[name] = {
            "videos": len(videos),
            "discovery": name.lower() in DISCOVERY_CHANNELS,
            "features": feature_win_rates(build_pairs(videos), FEATURES),
        }

    predictions = {}
    for feature in FEATURES:
        shares = [
            c["features"][feature]["win_share"]
            for c in channels.values()
            if not c["discovery"] and c["features"][feature]["pairs"] >= MIN_PAIRS
        ]
        predictions[feature] = verdict(shares, PREDICTIONS[feature])
    return {"channels": channels, "predictions": predictions}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="channel,video_id,title,upload_date,views[,duration_sec]")
    args = parser.parse_args()
    print(json.dumps(replicate(load_csv(args.csv)), indent=2))


if __name__ == "__main__":
    main()

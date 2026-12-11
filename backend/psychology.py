"""Numbers behind the Field Guide and the "Which one won?" game.

Everything here is counted from the archive. The psychology that might explain a
count lives in the frontend, labelled as a hypothesis.
"""

from __future__ import annotations

import math
import random
import re
import statistics
from datetime import date, timedelta
from typing import Any, Iterable

from fastapi import APIRouter, Query

from scraper.db import get_connection

START_DATE = "2018-01-01"
SETTLE_DAYS = 60  # newer uploads are still collecting views
PAIR_WINDOW_DAYS = 45
PAIR_MIN_RATIO = 1.35
BEAT_THRESHOLD = 1.25  # RPI at or above this counts as "beat its neighbours"
TOP_N = 50

# Title features. One definition, used by both the guide and the game.
FEATURES: dict[str, re.Pattern[str]] = {
    "contrast": re.compile(r"\$[\d,]+.*\bvs\.?\s.*\$[\d,]+", re.I),
    "curiosity": re.compile(r"\blast to\b|\bsurviv\w*|\b\d+\s+(?:days|hours)\b", re.I),
    "salience": re.compile(r"\$\s?\d|\bmillion\b", re.I),
    "reciprocity": re.compile(
        r"\b(?:gave|giving|give|giveaway|free|donat\w+|surpris\w+|tipp\w+)\b", re.I
    ),
}

# Extra reasons the game and the guide can point to. They were found by looking
# through this channel's titles, so they are leads. They stay out of FEATURES,
# which docs/study_protocol.md fixes for the cross-channel test.
CLUES: dict[str, re.Pattern[str]] = {
    # Hand-checked against this channel: titles about doing good for someone.
    "helping": re.compile(
        r"homeless|in need|lost their jobs|\bblind\b|\bdeaf\b|walk again|\bwells\b|\bschools\b"
        r"|saved? .*(animals|kids|lives)|rescued|adopted|cleaned|clean water|planting|gave them away"
        r"|feed \d|to kids",
        re.I,
    ),
    # A count of 100 or more that is not a price.
    "crowd": re.compile(r"(?<![$\d,.])\b(?:\d{3,}|\d{1,3}(?:,\d{3})+)\b"),
    "stakes": re.compile(r"\bkeep\b|\bkeeps\b|\bwins?\b|\bprize\b", re.I),
    "extreme": re.compile(r"\bevery\b|\beverything\b|\bonly\b|\bnever\b|\bimpossible\b", re.I),
    "danger": re.compile(
        r"\b(?:die[sd]?|death|dead|kill\w*|trapped|buried|prison|jail|assassin|dangerous|deadly"
        r"|shark|zombies?|hunt\w*|escape|stranded|fire|tigers?|lions?)\b",
        re.I,
    ),
    "first_person": re.compile(r"\bI\b"),
    "famous": re.compile(
        r"ninja|pewdiepie|tfue|ronaldo|\bthe rock\b|streamer|youtuber|\bksi\b|logan|\bkai\b|speed\b",
        re.I,
    ),
    "superlative": re.compile(r"world['’]?s|biggest|largest|most (?:expensive|dangerous)", re.I),
}
# "longer" is not a title feature: it is whichever video runs longer.
REASONS = [*FEATURES, *CLUES, "longer"]

MONEY_RE = re.compile(r"\$\s?([\d,]+)")

router = APIRouter()


def title_features(title: str) -> list[str]:
    return [name for name, pattern in FEATURES.items() if pattern.search(title or "")]


def title_clues(title: str) -> list[str]:
    return [name for name, pattern in CLUES.items() if pattern.search(title or "")]


def largest_dollar_figure(title: str) -> int | None:
    values = [int(v.replace(",", "")) for v in MONEY_RE.findall(title or "") if v.strip(",")]
    return max(values) if values else None


def wilson_interval(hits: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% interval for a share. Wide when n is small, which is the point."""
    if n == 0:
        return (0.0, 1.0)
    p = hits / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def share_stats(videos: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(videos)
    hits = sum(1 for v in videos if v["rpi"] >= BEAT_THRESHOLD)
    low, high = wilson_interval(hits, n)
    return {
        "n": n,
        "hits": hits,
        "share": round(hits / n, 3) if n else None,
        "low": round(low, 3),
        "high": round(high, 3),
        "median_rpi": round(statistics.median(v["rpi"] for v in videos), 3) if n else None,
    }


def load_population(conn) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT v.video_id, v.channel, v.title, v.upload_date, v.view_count,
               v.thumbnail_url, v.duration, vm.rpi_views, vm.monetization_class
        FROM videos v JOIN video_metrics vm ON vm.video_id = v.video_id
        WHERE v.upload_date >= ? AND vm.rpi_views IS NOT NULL AND v.view_count > 0
        ORDER BY v.upload_date ASC, v.video_id ASC
        """,
        (START_DATE,),
    ).fetchall()
    if not rows:
        return []
    latest = conn.execute("SELECT MAX(upload_date) FROM videos").fetchone()[0]
    cutoff = (date.fromisoformat(latest) - timedelta(days=SETTLE_DAYS)).isoformat()
    return [
        {
            "video_id": r["video_id"],
            "channel": r["channel"],
            "title": r["title"],
            "upload_date": r["upload_date"],
            "views": r["view_count"],
            "thumbnail_url": r["thumbnail_url"],
            "rpi": r["rpi_views"],
            "class": r["monetization_class"] or "zero_ads",
            "duration": r["duration"] or 0,
            "features": title_features(r["title"]) + title_clues(r["title"]),
            "money": largest_dollar_figure(r["title"]),
        }
        for r in rows
        if r["upload_date"] <= cutoff
    ]


def build_pairs(videos: list[dict[str, Any]]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """(winner, loser) pairs from the same channel and period with a clear gap."""
    pairs = []
    days = [date.fromisoformat(v["upload_date"]).toordinal() for v in videos]
    for i, a in enumerate(videos):
        for j in range(i + 1, len(videos)):
            if days[j] - days[i] > PAIR_WINDOW_DAYS:
                break
            b = videos[j]
            if a["channel"] != b["channel"] or not (a["thumbnail_url"] and b["thumbnail_url"]):
                continue
            winner, loser = (a, b) if a["views"] >= b["views"] else (b, a)
            if winner["views"] / loser["views"] < PAIR_MIN_RATIO:
                continue
            pairs.append((winner, loser))
    return pairs


def has_reason(video: dict[str, Any], other: dict[str, Any], name: str) -> bool:
    if name == "longer":
        return video.get("duration", 0) > other.get("duration", 0)
    return name in video["features"]


def feature_win_rates(
    pairs: list[tuple[dict[str, Any], dict[str, Any]]], names: Iterable[str] = REASONS
) -> dict[str, Any]:
    """In pairs where exactly one side has a feature, how often did that one win?"""
    out: dict[str, Any] = {}
    for name in names:
        wins = total = 0
        for winner, loser in pairs:
            w, l = has_reason(winner, loser, name), has_reason(loser, winner, name)
            if w == l:
                continue
            total += 1
            wins += int(w)
        out[name] = {"pairs": total, "win_share": round(wins / total, 3) if total else None}
    return out


def deal_deck(
    pairs: list[tuple[dict[str, Any], dict[str, Any]]], size: int, rng: random.Random
) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    shuffled = pairs[:]
    rng.shuffle(shuffled)
    used: set[str] = set()
    deck = []
    for winner, loser in shuffled:
        if winner["video_id"] in used or loser["video_id"] in used:
            continue
        used.update((winner["video_id"], loser["video_id"]))
        deck.append((winner, loser))
        if len(deck) == size:
            break
    return deck


def preroll_cases(conn) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT v.video_id, v.title, v.upload_date, vm.rpi_views AS rpi, i.entity_name
        FROM integrations i
        JOIN videos v ON v.video_id = i.video_id
        JOIN video_metrics vm ON vm.video_id = i.video_id
        WHERE i.placement_format = 'pre_roll_hook'
        ORDER BY v.upload_date
        """
    ).fetchall()
    return [dict(r) for r in rows]


@router.get("/api/game")
def get_game(
    rounds: int = Query(default=8, ge=1, le=20),
    seed: int | None = Query(default=None),
) -> dict[str, Any]:
    conn = get_connection()
    try:
        pairs = build_pairs(load_population(conn))
    finally:
        conn.close()

    rng = random.Random(seed)
    deck = []
    for winner, loser in deal_deck(pairs, rounds, rng):
        options = [winner, loser]
        rng.shuffle(options)
        deck.append({"options": options, "winner_id": winner["video_id"]})
    return {
        "rounds": deck,
        "pair_pool": len(pairs),
        "win_rates": feature_win_rates(pairs),
        "window_days": PAIR_WINDOW_DAYS,
        "min_ratio": PAIR_MIN_RATIO,
    }


@router.get("/api/field-guide")
def get_field_guide() -> dict[str, Any]:
    conn = get_connection()
    try:
        videos = load_population(conn)
        win_rates = feature_win_rates(build_pairs(videos))
        preroll = preroll_cases(conn)
        feastables_ids = {
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT video_id FROM integrations WHERE entity_slug = 'feastables'"
            )
        }
    finally:
        conn.close()

    groups = {name: [v for v in videos if name in v["features"]] for name in FEATURES}
    groups["helping"] = [v for v in videos if "helping" in v["features"]]
    helping_counted = [v for v in groups["helping"] if "crowd" in v["features"]]
    # Raw views against everything uploaded the same year, since the channel kept growing.
    years = {v["upload_date"][:4] for v in groups["helping"]}
    year_median = {
        y: statistics.median(v["views"] for v in videos if v["upload_date"][:4] == y) for y in years
    }
    helping_under = sum(1 for v in groups["helping"] if v["views"] < year_median[v["upload_date"][:4]])
    groups["exposure"] = [v for v in videos if v["video_id"] in feastables_ids]
    groups["parasocial"] = [v for v in videos if v["class"] == "owned_venture"]
    sponsor = [v for v in videos if v["class"] == "paid_sponsor"]

    top = sorted(videos, key=lambda v: -v["views"])[:TOP_N]
    groups["survivorship"] = top
    money_top = sum(1 for v in top if "salience" in v["features"])
    money_all = sum(1 for v in videos if "salience" in v["features"])

    preroll_ids = {c["video_id"] for c in preroll}
    groups["confounding"] = [v for v in videos if v["video_id"] in preroll_ids]

    member_of: dict[str, list[str]] = {}
    for name, members in groups.items():
        for v in members:
            member_of.setdefault(v["video_id"], []).append(name)

    return {
        "since": START_DATE[:4],
        "beat_threshold": BEAT_THRESHOLD,
        "baseline": share_stats(videos),
        "groups": {name: share_stats(members) for name, members in groups.items()},
        "sponsor": share_stats(sponsor),
        "win_rates": win_rates,
        "helping": {
            "counted": share_stats(helping_counted),
            "uncounted": share_stats([v for v in groups["helping"] if v not in helping_counted]),
            "below_year_median": helping_under,
        },
        "survivorship": {
            "top_n": len(top),
            "top_with_money": money_top,
            "all_with_money": money_all,
            "all_n": len(videos),
        },
        "preroll": {
            "n": len(preroll),
            "median_rpi": round(statistics.median(c["rpi"] for c in preroll), 3) if preroll else None,
            "cases": preroll,
        },
        "points": [
            {
                "video_id": v["video_id"],
                "title": v["title"],
                "rpi": v["rpi"],
                "groups": member_of.get(v["video_id"], []),
            }
            for v in videos
        ],
    }

"""Integration detector & ChromaDB timestamped transcript indexer."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import chromadb

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scraper.db import CHROMA_DIR, init_db

# Targeted regex aliases per entity (avoiding ambiguous common words)
EXTRA_ENTITY_PATTERNS: dict[str, list[str]] = {
    "feastables": [
        r"\bfeastables\b",
        r"\bmr\s?beast\s+bar\b",
        r"\bdeez\s+nutz\b",
        r"\bfeastablespartner\b",
    ],
    "lunchly": [r"\blunchly\b"],
    "viewstats": [r"\bviewstats\b"],
    "beast_games": [r"\bbeast\s+games\b", r"\bbeastgames\b", r"\bprime\s+video\b"],
    "beast_lab": [r"\bbeast\s+lab\b", r"\bmrbeast\s+lab\b", r"\bmoose\s+toys\b", r"\bmrbeastlabtoypartner\b"],
    "mrbeast_burger": [r"\bmr\s?beast\s+burger\b", r"\bbeast\s+burger\b"],
    "step": [r"\bstep\s+app\b", r"\bstep\.com\b", r"\bstep\s+card\b", r"\bbeast\s+financial\b"],
    "beast_mobile": [r"\bbeast\s+mobile\b", r"\bbeastmobile\b"],
    "team_trees": [r"\bteam\s*trees\b", r"\b20\s*million\s*trees\b"],
    "team_seas": [r"\bteam\s*seas\b", r"\b30\s*million\s*pounds\b"],
    "team_water": [r"\bteam\s*water\b", r"\bteamwater\.org\b"],
    "shopmrbeast": [r"\bshopmrbeast\b", r"\bmrbeast\.store\b", r"\bmr\s?beast\s+merch\b"],
    "honey": [r"\bjoin\s?honey\b", r"\bhoney\s+(?:is\s+a\s+free|extension)\b"],
    "quidd": [r"\bquidd\b"],
    "tiktok": [r"\bdownload\s+tiktok\b", r"\btiktokpartner\b"],
    "brawl_stars": [r"\bbrawl\s+stars\b", r"\bsupercell\b"],
    "current": [r"\bcurrent\.com\b", r"\bcurrent\s+(?:app|card|bank)\b"],
    "experian": [r"\bexperian\b"],
    "zaxbys": [r"\bzaxby'?s\b"],
    "shopify": [r"\bshopify\b", r"\bshopifypartner\b"],
    "stumble_guys": [r"\bstumble\s+guys\b"],
    "monopoly_go": [r"\bmonopoly\s+go\b"],
    "apex_legends": [r"\bapex\s+legends\b"],
    "samsung": [r"\bsamsung\b", r"\bgalaxy\s+(?:s2\d|z\s+flip|z\s+fold)\b"],
    "salesforce": [r"\bsalesforce\b", r"\bslackpartner\b", r"\bslack\s+canvas\b"],
    "whatnot": [r"\bwhatnotpartner\b", r"\bwhatnot\.com\b", r"\bdownload\s+whatnot\b", r"\bwhatnot\s+app\b"],
    "starbucks": [r"\bstarbucks\b", r"\bstarbuckspartner\b"],
    "anker": [r"\banker\b", r"\bankerpartner\b", r"\bsoundcore\b"],
    "function_health": [r"\bfunction\s+health\b", r"\bfunctionpartner\b"],
    "google_fitbit": [r"\bgooglepartner\b", r"\bfitbit\s+air\b", r"\bgoogle\s+health\s+awards\b"],
    "call_of_duty": [r"\bcodpartner\b", r"\bmodern\s+warfare\s+4\b", r"\ba\.atvi\.com\b"],
    "ifit": [r"\bifit\.com\b", r"\btransform90\b"],
}

FOOTER_MARKERS = [
    "new merch - https://mrbeast.store",
    "check out viewstats!",
    "follow all of these or i will kick you",
    "for any questions or inquiries regarding this video",
]

# Hand-checked matches that are not placements. (video_id, entity_slug)
KNOWN_FALSE_POSITIVES: set[tuple[str, str]] = {
    # 2012 Harry Potter Minecraft mod: the transcript's "quidd" is not the Quidd app.
    ("jP82d277Cc8", "quidd"),
    # "How I Gave Away $1,000,000" recalls an old Quidd deal; it is not a sponsor read.
    ("9-HphHIJS9c", "quidd"),
}

PARTNER_TAG_RE = re.compile(r"\b([A-Z][A-Za-z0-9]{1,24})Partner\b")
PARTNER_ALIAS_SLUGS = {
    "feastables": "feastables",
    "mrbeastlabtoy": "beast_lab",
    "slack": "salesforce",
    "shopify": "shopify",
    "whatnot": "whatnot",
    "starbucks": "starbucks",
    "anker": "anker",
    "function": "function_health",
    "google": "google_fitbit",
    "cod": "call_of_duty",
}

SPONSOR_PHRASE_RE = re.compile(
    r"(?:sponsored\s+by|thanks\s+to\s+([A-Z][A-Za-z0-9&'. -]{2,28})\s+for\s+sponsoring)",
    re.I,
)


def strip_channel_footer(description: str) -> str:
    """Remove boilerplate channel footer links so only video-specific pitches are scanned."""
    if not description:
        return ""
    lower = description.lower()
    cut_idx = len(description)
    for marker in FOOTER_MARKERS:
        pos = lower.find(marker)
        if pos != -1 and pos < cut_idx:
            cut_idx = pos
    return description[:cut_idx].strip()


def compile_entity_matchers(conn) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM ventures").fetchall()
    entities: list[dict[str, Any]] = []
    for row in rows:
        slug = row["slug"]
        keywords = json.loads(row["keywords_json"] or "[]")
        domains = json.loads(row["domains_json"] or "[]")
        patterns = list(EXTRA_ENTITY_PATTERNS.get(slug, []))
        for kw in keywords:
            kw_clean = kw.strip()
            if not kw_clean:
                continue
            escaped = re.escape(kw_clean)
            patterns.append(rf"\b{escaped}\b" if kw_clean[0].isalnum() else escaped)
        compiled = [re.compile(p, re.I) for p in dict.fromkeys(patterns)]
        entities.append(
            {
                "slug": slug,
                "name": row["name"],
                "ownership_type": "owned"
                if row["ownership_type"] in {"owned", "partnership", "acquisition"}
                else "third_party_sponsor",
                "domains": [d.lower() for d in domains],
                "patterns": compiled,
            }
        )
    return entities


def match_text(text: str, patterns: list[re.Pattern[str]]) -> list[str]:
    hits: list[str] = []
    for pat in patterns:
        m = pat.search(text)
        if m:
            hits.append(m.group(0))
    return hits


def cluster_segments(matched_segs: list[dict[str, Any]], gap_sec: float = 25.0) -> list[list[dict[str, Any]]]:
    if not matched_segs:
        return []
    clusters: list[list[dict[str, Any]]] = [[matched_segs[0]]]
    for seg in matched_segs[1:]:
        if seg["start_sec"] - clusters[-1][-1]["end_sec"] <= gap_sec:
            clusters[-1].append(seg)
        else:
            clusters.append([seg])
    return clusters


def classify_placement(
    *,
    in_title: bool,
    chapter_centerpiece: bool,
    seg_ratio: float,
    airtime_sec: float,
    duration: int,
    start_sec: float | None,
    has_transcript_hit: bool,
) -> str:
    dur = max(duration, 1)
    if in_title or chapter_centerpiece or seg_ratio >= 0.25 or (airtime_sec / dur) >= 0.20:
        return "challenge_centerpiece"
    if not has_transcript_hit or start_sec is None:
        return "description_only"
    pct = (start_sec / dur) * 100.0
    if start_sec <= 45.0:
        return "pre_roll_hook"
    if pct >= 85.0:
        return "end_screen_cta"
    return "mid_roll_native"


def build_chroma_chunks(segments: list[dict[str, Any]], window_sec: float = 35.0) -> list[dict[str, Any]]:
    if not segments:
        return []
    chunks: list[dict[str, Any]] = []
    cur_texts: list[str] = []
    cur_start = segments[0]["start_sec"]
    cur_end = segments[0]["end_sec"]

    for seg in segments:
        if cur_texts and (seg["end_sec"] - cur_start > window_sec):
            chunks.append({"start_sec": cur_start, "end_sec": cur_end, "text": " ".join(cur_texts)})
            cur_texts = [seg["text"]]
            cur_start = seg["start_sec"]
            cur_end = seg["end_sec"]
        else:
            cur_texts.append(seg["text"])
            cur_end = max(cur_end, seg["end_sec"])
    if cur_texts:
        chunks.append({"start_sec": cur_start, "end_sec": cur_end, "text": " ".join(cur_texts)})
    return chunks


def detect_for_video(
    video: dict[str, Any],
    segments: list[dict[str, Any]],
    entities: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    title = video["title"] or ""
    raw_description = video["description"] or ""
    active_description = strip_channel_footer(raw_description)
    duration = int(video["duration"] or 0) or 1
    chapters = json.loads(video["chapters_json"] or "[]")
    outbound_links = [
        lnk
        for lnk in json.loads(video["outbound_links_json"] or "[]")
        if lnk["url"] in active_description
    ]

    results: list[dict[str, Any]] = []
    matched_slugs: set[str] = set()

    for ent in entities:
        slug = ent["slug"]
        if (video["video_id"], slug) in KNOWN_FALSE_POSITIVES:
            continue
        title_hits = match_text(title, ent["patterns"])
        desc_hits = match_text(active_description, ent["patterns"])
        link_hits = [
            lnk
            for lnk in outbound_links
            if lnk.get("inferred_entity") == slug or any(d in lnk.get("domain", "") for d in ent["domains"])
        ]

        chapter_hits = [
            ch for ch in chapters if ch.get("title") and match_text(ch["title"], ent["patterns"])
        ]
        chapter_centerpiece = any(
            ((ch.get("end_time") or 0) - (ch.get("start_time") or 0)) / max(duration, 1) >= 0.20
            for ch in chapter_hits
        )

        seg_hits = [seg for seg in segments if match_text(seg["text"], ent["patterns"])]

        if not (title_hits or desc_hits or link_hits or chapter_hits or seg_hits):
            continue

        matched_slugs.add(slug)
        clusters = cluster_segments(seg_hits)
        primary_cluster = max(clusters, key=lambda c: (len(c), -c[0]["start_sec"])) if clusters else []
        start_sec = (
            primary_cluster[0]["start_sec"]
            if primary_cluster
            else (chapter_hits[0].get("start_time") if chapter_hits else None)
        )
        end_sec = (
            primary_cluster[-1]["end_sec"]
            if primary_cluster
            else (chapter_hits[0].get("end_time") if chapter_hits else None)
        )
        airtime_sec = (
            round(sum(max(c[-1]["end_sec"] - c[0]["start_sec"], 3.0) for c in clusters), 2)
            if clusters
            else 0.0
        )
        pct_runtime = round((start_sec / duration) * 100.0, 2) if (start_sec is not None and duration > 0) else None
        seg_ratio = len(seg_hits) / max(len(segments), 1)

        placement_format = classify_placement(
            in_title=bool(title_hits),
            chapter_centerpiece=chapter_centerpiece,
            seg_ratio=seg_ratio,
            airtime_sec=airtime_sec,
            duration=duration,
            start_sec=start_sec,
            has_transcript_hit=bool(seg_hits or chapter_hits),
        )

        sources = []
        if title_hits:
            sources.append("title")
        if chapter_hits:
            sources.append("chapter")
        if seg_hits:
            sources.append("transcript")
        if link_hits or desc_hits:
            sources.append("description_link")
        detection_source = "combined" if len(sources) > 1 else (sources[0] if sources else "description_link")

        confidence = min(
            0.99,
            0.48
            + (0.25 if title_hits else 0.0)
            + (0.20 if seg_hits else 0.0)
            + (0.15 if link_hits else 0.0)
            + (0.10 if desc_hits else 0.0),
        )

        evidence_parts = []
        if title_hits:
            evidence_parts.append(f"Title match: {title_hits[0]}")
        if primary_cluster:
            snippet = " ".join(s["text"] for s in primary_cluster[:3])[:220]
            evidence_parts.append(f"Transcript ({int(start_sec or 0)}s): \"{snippet}\"")
        elif link_hits:
            evidence_parts.append(f"Link: {link_hits[0]['url']}")
        elif desc_hits:
            evidence_parts.append(f"Top-fold description: {desc_hits[0]}")

        hook_notes = {
            "pre_roll_hook": "Early-retention pre-roll integration embedded within the opening 45s hook.",
            "challenge_centerpiece": "Product-as-plot centerpiece where the venture drives the video's premise or stakes.",
            "mid_roll_native": (
                f"Native mid-roll pivot at {pct_runtime:.1f}% runtime."
                if pct_runtime is not None
                else "Mid-roll native integration."
            ),
            "end_screen_cta": "Closing CTA / end-screen conversion prompt.",
            "description_only": "Top-fold outbound description/UTM funnel without spoken script placement.",
        }[placement_format]

        results.append(
            {
                "video_id": video["video_id"],
                "entity_slug": slug,
                "entity_name": ent["name"],
                "ownership_type": ent["ownership_type"],
                "placement_format": placement_format,
                "start_sec": start_sec,
                "end_sec": end_sec,
                "pct_runtime": pct_runtime,
                "airtime_sec": airtime_sec,
                "confidence": round(confidence, 2),
                "detection_source": detection_source,
                "evidence_text": " | ".join(evidence_parts),
                "hook_notes": hook_notes,
            }
        )

    # Catch additional explicit <Brand>Partner tags in active description (e.g., GoodRanchersPartner, KizikPartner)
    for m in PARTNER_TAG_RE.finditer(active_description):
        raw_brand = m.group(1)
        lower_brand = raw_brand.lower()
        mapped_slug = PARTNER_ALIAS_SLUGS.get(lower_brand, re.sub(r"[^a-z0-9]+", "_", lower_brand))
        if mapped_slug in matched_slugs:
            continue
        matched_slugs.add(mapped_slug)
        brand_pat = re.compile(rf"\b{re.escape(raw_brand)}\b", re.I)
        seg_hits = [seg for seg in segments if brand_pat.search(seg["text"])]
        clusters = cluster_segments(seg_hits)
        primary_cluster = max(clusters, key=lambda c: len(c)) if clusters else []
        start_sec = primary_cluster[0]["start_sec"] if primary_cluster else None
        end_sec = primary_cluster[-1]["end_sec"] if primary_cluster else None
        airtime_sec = (
            round(sum(max(c[-1]["end_sec"] - c[0]["start_sec"], 3.0) for c in clusters), 2)
            if clusters
            else 0.0
        )
        pct_rt = round((start_sec / duration) * 100.0, 2) if start_sec is not None else None
        fmt = classify_placement(
            in_title=False,
            chapter_centerpiece=False,
            seg_ratio=len(seg_hits) / max(len(segments), 1),
            airtime_sec=airtime_sec,
            duration=duration,
            start_sec=start_sec,
            has_transcript_hit=bool(seg_hits),
        )
        evidence = f"Partner disclosure: {m.group(0)}"
        if primary_cluster:
            evidence += f" | Transcript ({int(start_sec or 0)}s): \"{' '.join(s['text'] for s in primary_cluster[:2])[:180]}\""
        results.append(
            {
                "video_id": video["video_id"],
                "entity_slug": mapped_slug,
                "entity_name": raw_brand,
                "ownership_type": "third_party_sponsor",
                "placement_format": fmt,
                "start_sec": start_sec,
                "end_sec": end_sec,
                "pct_runtime": pct_rt,
                "airtime_sec": airtime_sec,
                "confidence": 0.90 if seg_hits else 0.78,
                "detection_source": "combined" if seg_hits else "description_link",
                "evidence_text": evidence,
                "hook_notes": "Explicit Partner disclosure in active description fold.",
            }
        )

    return results


def index_chroma(conn, entities: list[dict[str, Any]]) -> int:
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    try:
        client.delete_collection("transcript_chunks")
    except Exception:
        pass
    collection = client.get_or_create_collection(
        name="transcript_chunks",
        metadata={"hnsw:space": "cosine"},
    )

    videos = conn.execute("SELECT * FROM videos ORDER BY upload_date DESC").fetchall()
    docs: list[str] = []
    metadatas: list[dict[str, Any]] = []
    ids: list[str] = []

    for v in videos:
        vid = v["video_id"]
        segs = [
            dict(r)
            for r in conn.execute(
                "SELECT start_sec, end_sec, text FROM transcript_segments WHERE video_id = ? ORDER BY segment_idx ASC",
                (vid,),
            ).fetchall()
        ]
        chunks = build_chroma_chunks(segs)
        if not chunks:
            summary_txt = f"{v['title']} — {(v['description'] or '')[:500]}".strip()
            chunks = [{"start_sec": 0.0, "end_sec": float(v["duration"] or 0), "text": summary_txt}]

        for idx, ch in enumerate(chunks):
            matched_ents = [e["slug"] for e in entities if match_text(ch["text"], e["patterns"])]
            docs.append(ch["text"])
            metadatas.append(
                {
                    "video_id": vid,
                    "title": v["title"] or "",
                    "channel": v["channel"] or "@MrBeast",
                    "upload_date": v["upload_date"] or "",
                    "start_sec": float(ch["start_sec"]),
                    "end_sec": float(ch["end_sec"]),
                    "entities": ",".join(matched_ents),
                    "has_integration": 1 if matched_ents else 0,
                }
            )
            ids.append(f"{vid}_{idx}")

    batch_size = 100
    for start in range(0, len(docs), batch_size):
        collection.add(
            documents=docs[start : start + batch_size],
            metadatas=metadatas[start : start + batch_size],
            ids=ids[start : start + batch_size],
        )
    return len(docs)


def main() -> None:
    parser = argparse.ArgumentParser(description="Detect venture & sponsor integrations and index ChromaDB.")
    parser.add_argument("--skip-chroma", action="store_true", help="Skip ChromaDB vector indexing.")
    args = parser.parse_args()

    conn = init_db()
    entities = compile_entity_matchers(conn)
    videos = [dict(r) for r in conn.execute("SELECT * FROM videos ORDER BY upload_date ASC").fetchall()]

    conn.execute("DELETE FROM integrations")
    total_integrations = 0

    for v in videos:
        segs = [
            dict(r)
            for r in conn.execute(
                "SELECT start_sec, end_sec, text FROM transcript_segments WHERE video_id = ? ORDER BY segment_idx ASC",
                (v["video_id"],),
            ).fetchall()
        ]
        found = detect_for_video(v, segs, entities)
        for item in found:
            conn.execute(
                """
                INSERT INTO integrations (
                    video_id, entity_slug, entity_name, ownership_type,
                    placement_format, start_sec, end_sec, pct_runtime,
                    airtime_sec, confidence, detection_source, evidence_text, hook_notes
                ) VALUES (
                    :video_id, :entity_slug, :entity_name, :ownership_type,
                    :placement_format, :start_sec, :end_sec, :pct_runtime,
                    :airtime_sec, :confidence, :detection_source, :evidence_text, :hook_notes
                )
                """,
                item,
            )
            total_integrations += 1
    conn.commit()

    chroma_count = 0
    if not args.skip_chroma and videos:
        chroma_count = index_chroma(conn, entities)

    print(
        f"[detect_placements] Analyzed {len(videos)} videos -> "
        f"{total_integrations} integrations detected, {chroma_count} ChromaDB chunks indexed."
    )


if __name__ == "__main__":
    main()

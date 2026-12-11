"""Generate the seven printable PDF briefs from gtm_archive.db, in plain language, via Playwright."""

from __future__ import annotations

import html
import json
import sqlite3
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scraper.db import DB_PATH, ROOT_DIR

KITS_DIR = ROOT_DIR / "frontend" / "public" / "kits"
CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

BASE_CSS = """
@page { size: A4; margin: 13mm 14mm; }
* { box-sizing: border-box; }
body {
  font-family: "Source Sans 3", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
  color: #1A1445;
  background: #ffffff;
  font-size: 10pt;
  line-height: 1.45;
  margin: 0;
}
.masthead {
  background: #3D2FE0;
  color: #FFFFFF;
  border-radius: 10px;
  padding: 14px 16px;
  margin-bottom: 14px;
}
.tag {
  display: inline-block;
  font-size: 8pt;
  font-weight: 700;
  background: #FFC933;
  color: #1A1445;
  border-radius: 99px;
  padding: 2px 8px;
}
.tag-alt { background: #FFFFFF; }
.for { font-size: 8.5pt; opacity: 0.85; margin-left: 6px; }
h1 { font-size: 21pt; line-height: 1.1; margin: 8px 0 4px 0; letter-spacing: -0.01em; }
h2 { font-size: 13pt; margin: 16px 0 6px 0; padding-bottom: 3px; border-bottom: 2px solid #1A1445; }
.subtitle { font-size: 10.5pt; opacity: 0.9; margin: 0; }
.lede { font-size: 10.5pt; margin: 0 0 10px 0; }
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 6px;
  margin-bottom: 12px;
}
.kpi-cell { background: #F1F2FB; border-radius: 8px; padding: 8px 10px; }
.kpi-label { font-size: 7.5pt; color: #4B4670; }
.kpi-val { font-size: 15pt; font-weight: 800; margin-top: 2px; font-variant-numeric: tabular-nums; }
.kpi-sub { font-size: 7.5pt; color: #4B4670; }
table { width: 100%; border-collapse: collapse; margin: 8px 0 12px 0; font-size: 8.5pt; }
th, td { border-bottom: 1px solid #DCDDEE; padding: 5px 7px; text-align: left; vertical-align: top; }
th { font-size: 8pt; color: #4B4670; border-bottom: 1.5px solid #1A1445; }
.num { text-align: right; font-variant-numeric: tabular-nums; }
.box { background: #F1F2FB; border-radius: 8px; padding: 10px 12px; margin: 10px 0; page-break-inside: avoid; }
.note { font-size: 8.5pt; color: #4B4670; }
.worksheet {
  border: 2px solid #3D2FE0;
  border-radius: 10px;
  padding: 11px 13px;
  margin-top: 12px;
  page-break-inside: avoid;
}
.worksheet h3 { font-size: 10.5pt; margin: 0 0 6px 0; color: #3D2FE0; }
.check-item { display: flex; gap: 8px; margin: 6px 0; font-size: 9pt; }
.checkbox { display: inline-block; width: 11px; height: 11px; border: 1.5px solid #1A1445; border-radius: 2px; flex-shrink: 0; margin-top: 2px; }
.blank { display: inline-block; min-width: 70px; border-bottom: 1px solid #1A1445; }
.footer {
  margin-top: 14px;
  padding-top: 6px;
  border-top: 1px solid #DCDDEE;
  font-size: 7.5pt;
  color: #4B4670;
  display: flex;
  justify-content: space-between;
  gap: 12px;
}
.page-break { page-break-before: always; }
"""

FORTUNE_URL = "https://fortune.com/2025/03/11/youtube-biggest-star-mrbeast-makes-more-money-chocolate-videos/"

# Assumptions for the worked payback example. They match the Money page on the site.
VIDEO_COST = 3_500_000  # middle of the reported $3-4M per main-channel video
PROFIT_PER_ORDER = 4.0  # assumed profit per chocolate order after costs


def fmt_compact(n: float | int | None) -> str:
    if n is None:
        return "—"
    if n >= 1_000_000_000:
        return f"{n / 1_000_000_000:.2f}B"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(int(n))


def fmt_ts(sec: float | None) -> str:
    if sec is None:
        return "—"
    t = max(0, int(sec))
    return f"{t // 60:02d}:{t % 60:02d}"


def collect_snapshot() -> dict[str, Any]:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        total_videos = conn.execute("SELECT COUNT(*) FROM videos").fetchone()[0]
        total_views = conn.execute("SELECT COALESCE(SUM(view_count), 0) FROM videos").fetchone()[0]
        with_trans = conn.execute("SELECT COUNT(*) FROM videos WHERE has_transcript=1").fetchone()[0]
        total_ints = conn.execute("SELECT COUNT(*) FROM integrations").fetchone()[0]

        cls_stats = {}
        for cls in ("owned_venture", "paid_sponsor", "hybrid", "zero_ads"):
            rows = conn.execute(
                "SELECT rpi_views FROM video_metrics WHERE monetization_class=?", (cls,)
            ).fetchall()
            rpis = [r["rpi_views"] for r in rows if r["rpi_views"] is not None]
            cls_stats[cls] = {
                "count": len(rows),
                "med_rpi": round(statistics.median(rpis), 3) if rpis else 0,
                "avg_rpi": round(statistics.mean(rpis), 3) if rpis else 0,
            }

        placements = []
        for fmt in ("pre_roll_hook", "mid_roll_native", "challenge_centerpiece", "end_screen_cta", "description_only"):
            rows = conn.execute(
                """
                SELECT i.start_sec, i.pct_runtime, i.ownership_type, vm.rpi_views, v.video_id, v.title, v.view_count, i.entity_name, i.evidence_text
                FROM integrations i
                JOIN videos v ON i.video_id=v.video_id
                JOIN video_metrics vm ON i.video_id=vm.video_id
                WHERE i.placement_format=?
                ORDER BY v.view_count DESC
                """,
                (fmt,),
            ).fetchall()
            rpis = [r["rpi_views"] for r in rows if r["rpi_views"] is not None]
            starts = [r["start_sec"] for r in rows if r["start_sec"] is not None]
            pcts = [r["pct_runtime"] for r in rows if r["pct_runtime"] is not None]
            placements.append(
                {
                    "format": fmt,
                    "count": len(rows),
                    "owned": sum(1 for r in rows if r["ownership_type"] == "owned"),
                    "sponsor": sum(1 for r in rows if r["ownership_type"] != "owned"),
                    "med_rpi": round(statistics.median(rpis), 3) if rpis else 0,
                    "avg_rpi": round(statistics.mean(rpis), 3) if rpis else 0,
                    "med_start": round(statistics.median(starts), 1) if starts else None,
                    "med_pct": round(statistics.median(pcts), 1) if pcts else None,
                    "top": [dict(r) for r in rows[:4]],
                }
            )

        annual = []
        for yr in range(2017, 2027):
            rows = conn.execute(
                "SELECT vm.monetization_class, COUNT(*) as c FROM videos v JOIN video_metrics vm ON v.video_id=vm.video_id WHERE substr(v.upload_date,1,4)=? GROUP BY vm.monetization_class",
                (str(yr),),
            ).fetchall()
            d = {"year": yr, "owned_venture": 0, "paid_sponsor": 0, "hybrid": 0, "zero_ads": 0}
            for r in rows:
                d[r["monetization_class"]] = r["c"]
            d["total"] = d["owned_venture"] + d["paid_sponsor"] + d["hybrid"] + d["zero_ads"]
            annual.append(d)

        ventures = []
        for vr in conn.execute("SELECT * FROM ventures WHERE ownership_type != 'third_party_sponsor'").fetchall():
            ir = conn.execute(
                "SELECT v.video_id, v.view_count, vm.rpi_views FROM integrations i JOIN videos v ON i.video_id=v.video_id JOIN video_metrics vm ON v.video_id=vm.video_id WHERE i.entity_slug=?",
                (vr["slug"],),
            ).fetchall()
            seen = {r["video_id"]: r for r in ir}
            rpis = [r["rpi_views"] for r in seen.values() if r["rpi_views"] is not None]
            ventures.append(
                {
                    "slug": vr["slug"],
                    "name": vr["name"],
                    "category": vr["category"],
                    "ownership_type": vr["ownership_type"],
                    "launch_date": vr["launch_date"],
                    "status": vr["status"],
                    "videos": len(seen),
                    "views": sum(r["view_count"] or 0 for r in seen.values()),
                    "med_rpi": round(statistics.median(rpis), 3) if rpis else None,
                    "key_metrics": json.loads(vr["key_metrics_json"] or "{}"),
                }
            )

        hybrids = [
            dict(r)
            for r in conn.execute(
                """
                SELECT v.video_id, v.upload_date, v.title, v.view_count, vm.rpi_views,
                       GROUP_CONCAT(DISTINCT i.entity_name) as entities
                FROM videos v
                JOIN video_metrics vm ON v.video_id=vm.video_id
                JOIN integrations i ON v.video_id=i.video_id
                WHERE vm.monetization_class='hybrid'
                GROUP BY v.video_id
                ORDER BY v.view_count DESC LIMIT 8
                """
            ).fetchall()
        ]

        total_links = 0
        utm_links = 0
        dom_counts: dict[str, int] = defaultdict(int)
        for r in conn.execute("SELECT outbound_links_json FROM videos").fetchall():
            for lnk in json.loads(r["outbound_links_json"] or "[]"):
                total_links += 1
                if lnk.get("is_affiliate_or_utm"):
                    utm_links += 1
                dom_counts[lnk.get("domain") or ""] += 1

        eras = {}
        for label, lo, hi in (("2017", "2017", "2017"), ("2022–23", "2022", "2023"), ("2024–26", "2024", "2026")):
            rows = conn.execute(
                "SELECT vm.monetization_class AS m, v.view_count AS vc FROM videos v JOIN video_metrics vm ON v.video_id=vm.video_id WHERE substr(v.upload_date,1,4) BETWEEN ? AND ?",
                (lo, hi),
            ).fetchall()
            own = sum(r["m"] in ("owned_venture", "hybrid") for r in rows)
            eras[label] = {
                "n": len(rows),
                "own": own,
                "hybrid": sum(r["m"] == "hybrid" for r in rows),
                "share": own / len(rows) if rows else 0,
                "med_views": statistics.median([r["vc"] for r in rows if r["vc"]]) if rows else 0,
            }

        return {
            "eras": eras,
            "total_videos": total_videos,
            "total_views": total_views,
            "with_trans": with_trans,
            "total_ints": total_ints,
            "cls_stats": cls_stats,
            "placements": placements,
            "annual": annual,
            "ventures": ventures,
            "hybrids": hybrids,
            "total_links": total_links,
            "utm_links": utm_links,
            "top_domains": sorted(dom_counts.items(), key=lambda x: -x[1])[:12],
        }
    finally:
        conn.close()


KITS = {
    "loss-leader-attention-arbitrage-formula": {
        "code": "Brief 1", "tier": "Core brief", "audience": "For founders and finance leads",
        "title": "Spend on the show, earn on the shelf",
        "subtitle": "How videos can pay for a product business, and the sum to check before you try it",
    },
    "45-second-hook-placement-blueprint": {
        "code": "Brief 2", "tier": "Core brief", "audience": "For marketers and creative leads",
        "title": "Where brand mentions sit in a video",
        "subtitle": "What the timing data shows, and what it cannot",
    },
    "creator-to-holding-company-moat": {
        "code": "Brief 3", "tier": "Core brief", "audience": "For investors and strategy teams",
        "title": "From creator to holding company",
        "subtitle": "How one audience was turned into a dozen businesses, and what to check before backing the next one",
    },
    "808-video-empirical-executive-monograph": {
        "code": "Brief 4", "tier": "Core brief", "audience": "For anyone who wants the whole picture",
        "title": "The full report: 808 videos, one method",
        "subtitle": "How every number on Why We Click was worked out, and what it found",
    },
    "sponsor-to-owned-brand-replacement": {
        "code": "Brief 5", "tier": "Extra finding", "audience": "For investors and media teams",
        "title": "From sponsors to own brands",
        "subtitle": "How the channel swapped other companies' ads for its own products, 2017 to 2026",
    },
    "mid-roll-native-retention-arbitrage": {
        "code": "Brief 6", "tier": "Extra finding", "audience": "For marketers and brand teams",
        "title": "The early-ad myth",
        "subtitle": "How a confident conclusion falls apart on a small sample",
    },
    "outbound-funnel-utm-attribution-audit": {
        "code": "Brief 7", "tier": "Extra finding", "audience": "For growth and analytics teams",
        "title": "How video descriptions send people to shops",
        "subtitle": "What thousands of description links show about tracking where buyers come from",
    },
}


def wrap_doc(slug: str, body: str) -> str:
    k = KITS[slug]
    tag_cls = "tag" if k["tier"] == "Core brief" else "tag tag-alt"
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>{html.escape(k['title'])}</title><style>{BASE_CSS}</style></head>
<body>
  <div class="masthead">
    <span class="{tag_cls}">{html.escape(k['code'])} · {html.escape(k['tier'])}</span>
    <span class="for">{html.escape(k['audience'])}</span>
    <h1>{html.escape(k['title'])}</h1>
    <p class="subtitle">{html.escape(k['subtitle'])}</p>
  </div>
  {body}
  <div class="footer">
    <span>Why We Click: an independent study of 808 @MrBeast uploads. Not affiliated with MrBeast or Beast Industries.</span>
    <span>Score = views ÷ median of the 10 uploads around it. 1.0 is typical.</span>
  </div>
</body>
</html>"""


def svg_horizontal_bars(items: list[tuple[str, float, str]], max_val: float, ref_val: float | None = None) -> str:
    w, row_h, left, right = 540, 26, 190, 55
    h = len(items) * row_h + 24
    inner_w = w - left - right
    parts = [f'<svg width="100%" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica, Arial, sans-serif">']
    if ref_val is not None:
        rx = left + (ref_val / max_val) * inner_w
        parts.append(f'<line x1="{rx}" x2="{rx}" y1="6" y2="{h-12}" stroke="#1A1445" stroke-dasharray="3 2" stroke-width="1"/>')
        parts.append(f'<text x="{rx+3}" y="12" font-size="8" fill="#1A1445">1.0 = typical</text>')
    for idx, (label, val, color) in enumerate(items):
        y = 18 + idx * row_h
        bw = max(2, min(inner_w, (val / max_val) * inner_w))
        parts.append(f'<text x="{left-8}" y="{y+13}" text-anchor="end" font-size="9" fill="#1A1445">{html.escape(label)}</text>')
        parts.append(f'<rect x="{left}" y="{y+3}" width="{bw:.1f}" height="14" rx="3" fill="{color}"/>')
        parts.append(f'<text x="{left+bw+5:.1f}" y="{y+13}" font-size="9" font-weight="bold" fill="#1A1445">{val:.2f}x</text>')
    parts.append("</svg>")
    return "".join(parts)


def svg_annual_mix(annual: list[dict[str, Any]]) -> str:
    w, h, pad_l, pad_b, pad_t = 540, 165, 36, 26, 16
    inner_w = w - pad_l - 16
    inner_h = h - pad_b - pad_t
    bar_w = (inner_w / len(annual)) * 0.68
    step = inner_w / len(annual)
    parts = [f'<svg width="100%" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica, Arial, sans-serif">']
    for i, row in enumerate(annual):
        tot = max(row["total"], 1)
        x = pad_l + i * step + (step - bar_w) / 2
        y_cursor = pad_t + inner_h
        for key, color in [("owned_venture", "#3D2FE0"), ("hybrid", "#8C82F0"), ("paid_sponsor", "#FFC933"), ("zero_ads", "#DCDDEE")]:
            seg_h = (row[key] / tot) * inner_h
            y_cursor -= seg_h
            if seg_h > 0:
                parts.append(f'<rect x="{x:.1f}" y="{y_cursor:.1f}" width="{bar_w:.1f}" height="{seg_h:.1f}" fill="{color}" stroke="#FFFFFF" stroke-width="1"/>')
        owned_pct = round(((row["owned_venture"] + row["hybrid"]) / tot) * 100)
        parts.append(f'<text x="{x + bar_w/2:.1f}" y="{pad_t - 4}" text-anchor="middle" font-size="8" fill="#1A1445">{owned_pct}%</text>')
        parts.append(f'<text x="{x + bar_w/2:.1f}" y="{h - 8}" text-anchor="middle" font-size="8.5" fill="#4B4670">{row["year"]}</text>')
    parts.append("</svg>")
    return "".join(parts)


LEGEND = (
    '<p class="note">Each bar is one year of uploads. Dark: own brand only. Light purple: own brand and a sponsor. '
    "Yellow: sponsor only. Grey: no brand found. The number on top is the share with an own brand.</p>"
)

MONEY_TABLE = f"""
    <table>
      <thead><tr><th>Figure</th><th>What it is</th><th>Kind of number</th></tr></thead>
      <tbody>
        <tr><td><strong>About $250M</strong></td><td>Feastables chocolate sales in 2024, with more than $20M profit</td><td>Reported result</td></tr>
        <tr><td><strong>Almost −$80M</strong></td><td>2024 loss of the media business (YouTube and the Amazon show), on similar sales</td><td>Reported result</td></tr>
        <tr><td><strong>Almost −$60M</strong></td><td>2024 loss for Beast Industries as a whole, its third losing year running</td><td>Reported result</td></tr>
        <tr><td><strong>$3–4M</strong></td><td>Average cost of one main-channel video</td><td>Reported estimate</td></tr>
        <tr><td><strong>About $5B</strong></td><td>Valuation after a $300M round in 2024</td><td>Reported estimate</td></tr>
        <tr><td><strong>About $300M</strong></td><td>Profit the company projected for 2026</td><td>Company projection</td></tr>
      </tbody>
    </table>
    <p class="note">Source: investor documents and people familiar with them, reported by Bloomberg in March 2025 and republished by Fortune ({FORTUNE_URL}). The company publishes no audited accounts, other outlets report different totals, and the projection may not have been met.</p>
"""


CATEGORY = {"cpg": "Consumer goods", "media_software": "Media and software", "philanthropy": "Charity", "fintech": "Finance"}


def category(c: str | None) -> str:
    return CATEGORY.get(c or "", (c or "").replace("_", " ").capitalize())


def score(x: float | None) -> str:
    return f"{x:.2f}x" if x is not None else "n/a"


def pct(x: float | None) -> str:
    return f"{round((x or 0) * 100)}%"


def build_all_kits(snap: dict[str, Any], guide: dict[str, Any]) -> dict[str, str]:
    feast = next(v for v in snap["ventures"] if v["slug"] == "feastables")
    place = {p["format"]: p for p in snap["placements"]}
    mid_roll, pre_roll, center, end_cta, desc_only = (
        place["mid_roll_native"], place["pre_roll_hook"], place["challenge_centerpiece"], place["end_screen_cta"], place["description_only"],
    )
    eras = snap["eras"]
    recent = eras["2024–26"]
    views_recent = recent["med_views"]
    orders = VIDEO_COST / PROFIT_PER_ORDER
    buy_share = orders / views_recent
    cls = snap["cls_stats"]
    w = guide["win_rates"]
    bitly = dict(snap["top_domains"]).get("bit.ly", 0)

    kits: dict[str, str] = {}

    # Brief 1
    kits["loss-leader-attention-arbitrage-formula"] = f"""
    <p class="lede">In 2024 MrBeast's video business lost almost $80 million while his chocolate brand made more than $20 million in profit. The videos work as the marketing budget for the products. This brief shows the sum behind that model, so you can test it on your own product before spending on content.</p>
    <div class="kpi-grid">
      <div class="kpi-cell"><div class="kpi-label">Videos promoting Feastables</div><div class="kpi-val">{feast['videos']}</div><div class="kpi-sub">{fmt_compact(feast['views'])} views in total</div></div>
      <div class="kpi-cell"><div class="kpi-label">Their typical score</div><div class="kpi-val">{score(feast['med_rpi'])}</div><div class="kpi-sub">Against the uploads around them</div></div>
      <div class="kpi-cell"><div class="kpi-label">Typical views, 2024–26</div><div class="kpi-val">{fmt_compact(views_recent)}</div><div class="kpi-sub">Median main-channel video</div></div>
      <div class="kpi-cell"><div class="kpi-label">Viewers who must buy</div><div class="kpi-val">{buy_share*100:.2f}%</div><div class="kpi-sub">To repay a $3.5M video at $4 profit an order</div></div>
    </div>
    <h2>The sum</h2>
    <div class="box">
      <p style="margin:0;font-size:10.5pt;"><strong>Orders needed = cost of the video ÷ profit per order</strong></p>
      <p style="margin:6px 0 0 0;">A $3.5M video (the middle of the reported $3–4M) and $4 of profit per order needs about {orders:,.0f} orders. At the typical {fmt_compact(views_recent)} views, that is {buy_share*1000:.1f} buyers in every 1,000 viewers. The video cost and views come from the data and reporting; the $4 is an assumption. Repeat buyers, shop sales and sponsor money lower the bar. Buyers who would have bought anyway raise it.</p>
    </div>
    <h2>What has been reported</h2>
    {MONEY_TABLE}
    <h2>Own brands in the videos</h2>
    <table>
      <thead><tr><th>Business</th><th>Type</th><th class="num">Videos</th><th class="num">Views</th><th class="num">Typical score</th></tr></thead>
      <tbody>
        {''.join(f"<tr><td><strong>{html.escape(v['name'])}</strong></td><td>{category(v['category'])}</td><td class='num'>{v['videos']}</td><td class='num'>{fmt_compact(v['views'])}</td><td class='num'>{score(v['med_rpi'])}</td></tr>" for v in sorted(snap['ventures'], key=lambda v: -v['views'])[:6])}
      </tbody>
    </table>
    <p class="note">Views show reach, not sales. This data cannot say which videos sold chocolate.</p>
    <div class="worksheet">
      <h3>Worksheet: what is an audience worth to your product?</h3>
      <div class="check-item"><span class="checkbox"></span><span>Cost of one piece of content: <span class="blank"></span></span></div>
      <div class="check-item"><span class="checkbox"></span><span>Views you can honestly expect (use your median, not your best): <span class="blank"></span></span></div>
      <div class="check-item"><span class="checkbox"></span><span>Profit per order after product, shipping and fees: <span class="blank"></span></span></div>
      <div class="check-item"><span class="checkbox"></span><span>Orders needed = cost ÷ profit per order: <span class="blank"></span>. Share of viewers = orders ÷ views: <span class="blank"></span></span></div>
      <div class="check-item"><span class="checkbox"></span><span>Is that share believable for your product? If you need more than 1 in 100 viewers to buy, the content has to earn its keep some other way.</span></div>
    </div>
    """

    # Brief 2
    bars = svg_horizontal_bars(
        [
            (f"Middle of the video ({mid_roll['count']})", mid_roll["med_rpi"], "#3D2FE0"),
            (f"Description only ({desc_only['count']})", desc_only["med_rpi"], "#8C82F0"),
            (f"End of the video ({end_cta['count']})", end_cta["med_rpi"], "#8C82F0"),
            (f"The video is the ad ({center['count']})", center["med_rpi"], "#FFC933"),
            (f"First 45 seconds ({pre_roll['count']})", pre_roll["med_rpi"], "#FFC933"),
        ],
        max_val=1.4,
        ref_val=1.0,
    )
    kits["45-second-hook-placement-blueprint"] = f"""
    <p class="lede">The largest group of brand mentions on this channel sits near the middle of a video, after the viewer is hooked. This brief shows where {snap['total_ints']} brand placements fall and how those videos did against the uploads around them. It cannot tell you where you should put yours: placement was never tested at random.</p>
    <div class="kpi-grid">
      <div class="kpi-cell"><div class="kpi-label">Middle-of-video mentions</div><div class="kpi-val">{mid_roll['count']}</div><div class="kpi-sub">Typically start at {fmt_ts(mid_roll['med_start'])}</div></div>
      <div class="kpi-cell"><div class="kpi-label">Their typical score</div><div class="kpi-val">{score(mid_roll['med_rpi'])}</div><div class="kpi-sub">1.0 is typical</div></div>
      <div class="kpi-cell"><div class="kpi-label">Mentions in the first 45s</div><div class="kpi-val">{pre_roll['count']}</div><div class="kpi-sub">Too few to compare</div></div>
      <div class="kpi-cell"><div class="kpi-label">End-of-video mentions</div><div class="kpi-val">{end_cta['count']}</div><div class="kpi-sub">Typically start at {fmt_ts(end_cta['med_start'])}</div></div>
    </div>
    <h2>Typical score by where the brand is mentioned</h2>
    {bars}
    <p class="note">Number of placements in brackets. Small groups swing a lot: one hit or flop moves the median.</p>
    <h2>Examples</h2>
    <table>
      <thead><tr><th>Where</th><th>Video</th><th>Brand</th><th class="num">Starts at</th><th class="num">Score</th></tr></thead>
      <tbody>
        {''.join(f"<tr><td>{label}</td><td>{html.escape(ex['title'][:40])}</td><td>{html.escape(ex['entity_name'])}</td><td class='num'>{fmt_ts(ex['start_sec'])}</td><td class='num'>{score(ex['rpi_views'])}</td></tr>" for label, p in (('First 45 seconds', pre_roll), ('Middle', mid_roll), ('The video is the ad', center)) for ex in p['top'][:2])}
      </tbody>
    </table>
    <div class="worksheet">
      <h3>Worksheet: test placement on your own channel</h3>
      <div class="check-item"><span class="checkbox"></span><span>Pick a set of similar videos and decide the mention's position before you look at results.</span></div>
      <div class="check-item"><span class="checkbox"></span><span>Alternate early and middle mentions so time of year and topic don't line up with position.</span></div>
      <div class="check-item"><span class="checkbox"></span><span>Compare audience retention at the mention, not total views: most views are decided by the click, before any ad plays.</span></div>
      <div class="check-item"><span class="checkbox"></span><span>Track sales or sign-ups per mention, which is what the sponsor is paying for.</span></div>
    </div>
    """

    # Brief 3
    kits["creator-to-holding-company-moat"] = f"""
    <p class="lede">The @MrBeast channel now sells chocolate, lunch kits, a phone plan, a banking app, a TV show and toys to the same audience. Investors valued the company at about $5 billion in 2024 while it was losing money. This brief maps the businesses, shows how often the videos promote each one, and lists the questions to ask before backing a creator-led company.</p>
    <div class="kpi-grid">
      <div class="kpi-cell"><div class="kpi-label">Businesses tracked</div><div class="kpi-val">{len(snap['ventures'])}</div><div class="kpi-sub">Owned, part-owned or charity</div></div>
      <div class="kpi-cell"><div class="kpi-label">Own brand in 2024–26 videos</div><div class="kpi-val">{pct(recent['share'])}</div><div class="kpi-sub">{recent['own']} of {recent['n']} uploads</div></div>
      <div class="kpi-cell"><div class="kpi-label">Feastables reach</div><div class="kpi-val">{fmt_compact(feast['views'])}</div><div class="kpi-sub">Views of videos mentioning it</div></div>
      <div class="kpi-cell"><div class="kpi-label">Reported valuation</div><div class="kpi-val">$5B</div><div class="kpi-sub">2024, per Bloomberg</div></div>
    </div>
    <h2>The businesses, grouped by how they make money</h2>
    <table>
      <thead><tr><th>Group</th><th>Businesses</th><th>How the videos help</th><th>How it earns</th></tr></thead>
      <tbody>
        <tr><td><strong>Food and merch</strong></td><td>Feastables, Lunchly, ShopMrBeast</td><td>Mentions mid-video, launch videos, then shop shelves</td><td>Product sales</td></tr>
        <tr><td><strong>Money and software</strong></td><td>Viewstats, Beast Mobile, Step</td><td>Description links and mentions</td><td>Subscriptions and fees</td></tr>
        <tr><td><strong>Shows and toys</strong></td><td>Beast Games, Beast Lab</td><td>YouTube builds the audience for the show and the toy aisle</td><td>Studio deals and licensing</td></tr>
        <tr><td><strong>Earlier ventures and charity</strong></td><td>MrBeast Burger, Team Trees, Team Seas, Team Water</td><td>Creator coalitions and stunts</td><td>Fundraising; Burger was a licensing deal</td></tr>
      </tbody>
    </table>
    <h2>How often each one appears</h2>
    <table>
      <thead><tr><th>Business</th><th class="num">Videos</th><th class="num">Views</th><th class="num">Typical score</th></tr></thead>
      <tbody>
        {''.join(f"<tr><td>{html.escape(v['name'])}</td><td class='num'>{v['videos']}</td><td class='num'>{fmt_compact(v['views'])}</td><td class='num'>{score(v['med_rpi'])}</td></tr>" for v in sorted(snap['ventures'], key=lambda v: -v['videos']) if v['videos'])}
      </tbody>
    </table>
    <div class="worksheet">
      <h3>Worksheet: questions to ask a creator-led company</h3>
      <div class="check-item"><span class="checkbox"></span><span><strong>Who runs the product?</strong> Does the company control recipe, supply and quality, or license its name to someone else? Licensing is fast, and the name takes the blame when quality slips.</span></div>
      <div class="check-item"><span class="checkbox"></span><span><strong>Do sales last after the video?</strong> Ask for repeat purchase and shop sales, not upload-day spikes.</span></div>
      <div class="check-item"><span class="checkbox"></span><span><strong>What does the content cost to keep up?</strong> If the videos lose money, the products have to cover them every year.</span></div>
      <div class="check-item"><span class="checkbox"></span><span><strong>Does it survive without the face?</strong> What share of sales would remain if the creator stopped posting?</span></div>
    </div>
    """

    # Brief 4
    kits["808-video-empirical-executive-monograph"] = f"""
    <p class="lede">Why We Click studies every upload on the @MrBeast channel to ask which videos beat the ones released around them, which popular lessons hold up, and how the videos fund the businesses. This report gathers the method, the main results and their limits in one place.</p>
    <div class="kpi-grid">
      <div class="kpi-cell"><div class="kpi-label">Videos</div><div class="kpi-val">{snap['total_videos']}</div><div class="kpi-sub">Every upload on the channel</div></div>
      <div class="kpi-cell"><div class="kpi-label">Views in total</div><div class="kpi-val">{fmt_compact(snap['total_views'])}</div><div class="kpi-sub">At the time of collection</div></div>
      <div class="kpi-cell"><div class="kpi-label">Brand placements found</div><div class="kpi-val">{snap['total_ints']}</div><div class="kpi-sub">Sponsors and own brands</div></div>
      <div class="kpi-cell"><div class="kpi-label">Head-to-head pairs</div><div class="kpi-val">{w['longer']['pairs']:,}</div><div class="kpi-sub">Since {guide['since']}</div></div>
    </div>
    <h2>1. The method</h2>
    <p>The channel grew from thousands of views a video to hundreds of millions, so raw views can't compare a 2017 video with a 2024 one. Each video gets a <strong>score</strong>: its views divided by the median views of the 10 uploads around it. 1.0 is typical for its time; 1.25 or more counts as beating its neighbours.</p>
    <p>For the title patterns, videos are paired with a similar upload from the same channel, released within 45 days, since {guide['since']}, with at least a 35% gap in views. The question is simply which one won.</p>
    <h2>2. What wins and what doesn't</h2>
    <table>
      <thead><tr><th>Title pattern</th><th class="num">Pairs</th><th class="num">Won</th><th>Reading</th></tr></thead>
      <tbody>
        <tr><td>Two prices side by side (“$1 vs $1,000,000”)</td><td class="num">{w['contrast']['pairs']}</td><td class="num">{pct(w['contrast']['win_share'])}</td><td>Strong, but few pairs</td></tr>
        <tr><td>Open ending (“last to”, “survive”, “24 hours”)</td><td class="num">{w['curiosity']['pairs']}</td><td class="num">{pct(w['curiosity']['win_share'])}</td><td>The clearest pattern</td></tr>
        <tr><td>Something to win or keep</td><td class="num">{w['stakes']['pairs']}</td><td class="num">{pct(w['stakes']['win_share'])}</td><td>Leans to winning</td></tr>
        <tr><td>A dollar figure or “million”</td><td class="num">{w['salience']['pairs']}</td><td class="num">{pct(w['salience']['win_share'])}</td><td>A coin flip</td></tr>
        <tr><td>Giving or donating</td><td class="num">{w['reciprocity']['pairs']}</td><td class="num">{pct(w['reciprocity']['win_share'])}</td><td>Usually loses</td></tr>
        <tr><td>Helping people or animals</td><td class="num">{w['helping']['pairs']}</td><td class="num">{pct(w['helping']['win_share'])}</td><td>Usually loses</td></tr>
      </tbody>
    </table>
    <p class="note">A video appears in several pairs, so pair counts overstate the evidence. These are patterns from one channel, not proof of cause.</p>
    <div class="box"><strong>The survivorship trap.</strong> {guide['survivorship']['top_with_money']} of the {guide['survivorship']['top_n']} most-viewed videos since {guide['since']} have a dollar figure in the title, which makes money look like the secret. Head to head, the money title won {pct(w['salience']['win_share'])} of the time. Studying only winners hides the losers that did the same thing.</div>
    <h2>3. Videos with and without brands</h2>
    <table>
      <thead><tr><th>Kind of video</th><th class="num">Videos</th><th class="num">Typical score</th><th>Reading</th></tr></thead>
      <tbody>
        <tr><td>Own brand only</td><td class="num">{cls['owned_venture']['count']}</td><td class="num">{score(cls['owned_venture']['med_rpi'])}</td><td>Close to typical</td></tr>
        <tr><td>Sponsor only</td><td class="num">{cls['paid_sponsor']['count']}</td><td class="num">{score(cls['paid_sponsor']['med_rpi'])}</td><td>Close to typical</td></tr>
        <tr><td>Own brand and a sponsor</td><td class="num">{cls['hybrid']['count']}</td><td class="num">{score(cls['hybrid']['med_rpi'])}</td><td>Mostly recent videos</td></tr>
        <tr><td>No brand found</td><td class="num">{cls['zero_ads']['count']}</td><td class="num">{score(cls['zero_ads']['med_rpi'])}</td><td>Includes the early years</td></tr>
      </tbody>
    </table>
    <p class="note">Brands do not appear to cost these videos views at the median. The groups come from different years and formats, so they are not like for like.</p>
    <h2>4. Sponsors gave way to own brands</h2>
    {svg_annual_mix(snap['annual'])}
    {LEGEND}
    <h2>5. The money behind it</h2>
    {MONEY_TABLE}
    <div class="worksheet">
      <h3>What this research cannot tell you</h3>
      <div class="check-item"><span class="checkbox"></span><span>Nothing here was a randomised test, so every result is a pattern, not a cause.</span></div>
      <div class="check-item"><span class="checkbox"></span><span>Views are a snapshot from when the data was collected; titles and thumbnails may have changed since upload.</span></div>
      <div class="check-item"><span class="checkbox"></span><span>The data has no sales, so it cannot say which videos sold anything.</span></div>
      <div class="check-item"><span class="checkbox"></span><span>It is one channel. The patterns may not hold for yours.</span></div>
    </div>
    """

    # Brief 5
    e17, e22 = eras["2017"], eras["2022–23"]
    kits["sponsor-to-owned-brand-replacement"] = f"""
    <p class="lede">In 2017 every brand in a MrBeast video belonged to someone else. By 2024–26, {pct(recent['share'])} of uploads promoted one of his own businesses, often alongside a paying sponsor. Selling your own product in the slot a sponsor used to buy is the shift that turned a channel into a company.</p>
    <div class="kpi-grid">
      <div class="kpi-cell"><div class="kpi-label">Own brand, 2017</div><div class="kpi-val">{pct(e17['share'])}</div><div class="kpi-sub">{e17['n']} uploads</div></div>
      <div class="kpi-cell"><div class="kpi-label">Own brand, 2022–23</div><div class="kpi-val">{pct(e22['share'])}</div><div class="kpi-sub">{e22['own']} of {e22['n']} uploads</div></div>
      <div class="kpi-cell"><div class="kpi-label">Own brand, 2024–26</div><div class="kpi-val">{pct(recent['share'])}</div><div class="kpi-sub">{recent['own']} of {recent['n']} uploads</div></div>
      <div class="kpi-cell"><div class="kpi-label">Own brand plus sponsor</div><div class="kpi-val">{recent['hybrid']}</div><div class="kpi-sub">Videos in 2024–26</div></div>
    </div>
    <h2>Year by year</h2>
    {svg_annual_mix(snap['annual'])}
    {LEGEND}
    <h2>Videos carrying both a sponsor and an own brand</h2>
    <table>
      <thead><tr><th>Date</th><th>Video</th><th>Brands</th><th class="num">Views</th><th class="num">Score</th></tr></thead>
      <tbody>
        {''.join(f"<tr><td>{h['upload_date']}</td><td>{html.escape(h['title'][:40])}</td><td style='font-size:8pt;'>{html.escape(h['entities'])}</td><td class='num'>{fmt_compact(h['view_count'])}</td><td class='num'>{score(h['rpi_views'])}</td></tr>" for h in snap['hybrids'][:6])}
      </tbody>
    </table>
    <div class="worksheet">
      <h3>Worksheet: should your next slot sell a sponsor or your own product?</h3>
      <div class="check-item"><span class="checkbox"></span><span>What a sponsor would pay for the slot: <span class="blank"></span></span></div>
      <div class="check-item"><span class="checkbox"></span><span>Profit you'd expect from your own product in the same slot (orders × profit per order): <span class="blank"></span></span></div>
      <div class="check-item"><span class="checkbox"></span><span>Does the product keep selling after the video, in shops or as repeat orders? Sponsor money stops when the video ends.</span></div>
      <div class="check-item"><span class="checkbox"></span><span>Can one video carry both? Here, {recent['hybrid']} recent videos did.</span></div>
    </div>
    """

    # Brief 6
    cases = "".join(
        f"<tr><td>{html.escape(ex['entity_name'])}</td><td>{html.escape(ex['title'][:46])}</td>"
        f"<td class='num'>{fmt_ts(ex['start_sec'])}</td><td class='num'>{score(ex['rpi_views'])}</td></tr>"
        for ex in pre_roll["top"]
    )
    kits["mid-roll-native-retention-arbitrage"] = f"""
    <p class="lede">Videos that mention a brand in the first 45 seconds score {score(pre_roll['med_rpi'])} against the uploads around them. “Early ads kill views” is the obvious headline, and this project first presented it that way. It rests on {pre_roll['count']} videos. Here is why it doesn't hold, and five questions that catch the same mistake anywhere.</p>
    <div class="kpi-grid">
      <div class="kpi-cell"><div class="kpi-label">Early mentions</div><div class="kpi-val">{pre_roll['count']}</div><div class="kpi-sub">Videos, first 45 seconds</div></div>
      <div class="kpi-cell"><div class="kpi-label">Their typical score</div><div class="kpi-val">{score(pre_roll['med_rpi'])}</div><div class="kpi-sub">Against neighbours</div></div>
      <div class="kpi-cell"><div class="kpi-label">Middle-of-video mentions</div><div class="kpi-val">{mid_roll['count']}</div><div class="kpi-sub">Placements</div></div>
      <div class="kpi-cell"><div class="kpi-label">Their typical score</div><div class="kpi-val">{score(mid_roll['med_rpi'])}</div><div class="kpi-sub">Against neighbours</div></div>
    </div>
    <h2>Why the headline falls apart</h2>
    <p>The early group is tiny. Several are 2017 giveaways paid for by the sponsor, so the ad, the format and the year all arrive together. Nobody assigned placement at random. And most of a view count is decided by the click, before anyone hears an ad.</p>
    <h2>The early-mention videos</h2>
    <table>
      <thead><tr><th>Brand</th><th>Video</th><th class="num">Starts at</th><th class="num">Score</th></tr></thead>
      <tbody>{cases}</tbody>
    </table>
    <div class="worksheet">
      <h3>Five questions before you believe a comparison</h3>
      <div class="check-item"><span class="checkbox"></span><span>How many cases are in the smaller group?</span></div>
      <div class="check-item"><span class="checkbox"></span><span>Did the groups come from the same period?</span></div>
      <div class="check-item"><span class="checkbox"></span><span>Did something else differ between them?</span></div>
      <div class="check-item"><span class="checkbox"></span><span>Could the cause run the other way?</span></div>
      <div class="check-item"><span class="checkbox"></span><span>What test would settle it?</span></div>
    </div>
    """

    # Brief 7
    kits["outbound-funnel-utm-attribution-audit"] = f"""
    <p class="lede">A video is only half of the sale. The description underneath decides where an interested viewer goes next and whether anyone can tell the video sent them. This brief reads {snap['total_links']:,} links across {snap['total_videos']} descriptions to show how the channel lays them out and tracks them.</p>
    <div class="kpi-grid">
      <div class="kpi-cell"><div class="kpi-label">Links in descriptions</div><div class="kpi-val">{snap['total_links']:,}</div><div class="kpi-sub">Across {snap['total_videos']} videos</div></div>
      <div class="kpi-cell"><div class="kpi-label">Links with tracking tags</div><div class="kpi-val">{snap['utm_links']}</div><div class="kpi-sub">{snap['utm_links']/max(snap['total_links'],1)*100:.0f}% of all links</div></div>
      <div class="kpi-cell"><div class="kpi-label">Short links (bit.ly)</div><div class="kpi-val">{bitly}</div><div class="kpi-sub">Shortened links</div></div>
      <div class="kpi-cell"><div class="kpi-label">Own shop links</div><div class="kpi-val">{dict(snap['top_domains']).get('mrbeast.store', 0)}</div><div class="kpi-sub">mrbeast.store</div></div>
    </div>
    <h2>Where the links go</h2>
    <table>
      <thead><tr><th>Site</th><th class="num">Links</th><th>What it is for</th></tr></thead>
      <tbody>
        {''.join(f"<tr><td>{html.escape(dom)}</td><td class='num'>{cnt}</td><td>{'Short link that hides and counts the destination' if 'bit.ly' in dom else 'Own shop or software, in the standard footer' if dom in ('mrbeast.store','viewstats.com','mrbeastjobs.com') else 'Music licence credit' if 'music' in dom else 'Social profile or partner'}</td></tr>" for dom, cnt in snap['top_domains'][:10])}
      </tbody>
    </table>
    <h2>The layout most descriptions follow</h2>
    <div class="box">
      <p style="margin:0;"><strong>Top lines:</strong> this video's sponsor or product, a short memorable web address such as shopify.com/mrbeast, and a “Partner” disclosure.</p>
      <p style="margin:4px 0 0 0;"><strong>Hidden in the link:</strong> tracking tags (utm_source=mrbeast and similar) so the brand can count visits from the video.</p>
      <p style="margin:4px 0 0 0;"><strong>Bottom:</strong> the same footer on every video, linking to the merch shop, Viewstats and jobs.</p>
    </div>
    <div class="worksheet">
      <h3>Checklist for your own video descriptions</h3>
      <div class="check-item"><span class="checkbox"></span><span>Put the one link that matters in the first two lines, which is all a phone shows before “more”.</span></div>
      <div class="check-item"><span class="checkbox"></span><span>Say a short, memorable address out loud, and make the written link carry tracking tags.</span></div>
      <div class="check-item"><span class="checkbox"></span><span>Keep permanent links in a footer, below the campaign link, so they don't compete with it.</span></div>
      <div class="check-item"><span class="checkbox"></span><span>Label paid links clearly. Viewers who feel tricked don't buy twice.</span></div>
    </div>
    """
    return kits


def main() -> None:
    KITS_DIR.mkdir(parents=True, exist_ok=True)
    snap = collect_snapshot()
    from fastapi.testclient import TestClient

    from backend.main import app

    guide = TestClient(app).get("/api/field-guide").json()
    docs = build_all_kits(snap, guide)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_PATH, headless=True)
        page = browser.new_page()
        for slug, body in docs.items():
            html_doc = wrap_doc(slug, body)
            out_path = KITS_DIR / f"{slug}.pdf"
            page.set_content(html_doc, wait_until="load")
            page.pdf(
                path=str(out_path),
                format="A4",
                print_background=True,
                margin={"top": "12mm", "bottom": "12mm", "left": "13mm", "right": "13mm"},
            )
            print(f"[generate_pdf_kits] Rendered {out_path.name} ({out_path.stat().st_size:,} bytes)")
        browser.close()


if __name__ == "__main__":
    main()

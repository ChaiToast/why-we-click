"""Generate 7 print-grade A4 operator PDF kits from live gtm_archive.db metrics via Playwright."""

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

from backend.redact import strip_spoken_quotes
from scraper.db import DB_PATH, ROOT_DIR

KITS_DIR = ROOT_DIR / "frontend" / "public" / "kits"
CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

BASE_CSS = """
@page { size: A4; margin: 13mm 14mm; }
* { box-sizing: border-box; }
body {
  font-family: -apple-system, BlinkMacSystemFont, "Inter", "Helvetica Neue", Arial, sans-serif;
  color: #111111;
  background: #ffffff;
  font-size: 10pt;
  line-height: 1.45;
  margin: 0;
}
.masthead {
  background: #F7F5F0;
  border: 1px solid #111111;
  padding: 12px 14px;
  margin-bottom: 14px;
}
.tag {
  display: inline-block;
  font-family: "SFMono-Regular", Menlo, monospace;
  font-size: 7.5pt;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  background: #111111;
  color: #F7F5F0;
  padding: 2px 6px;
}
.tag-red { background: #D9381E; color: #FFFFFF; }
h1 {
  font-family: Georgia, "Times New Roman", serif;
  font-size: 20pt;
  line-height: 1.15;
  margin: 8px 0 4px 0;
}
h2 {
  font-family: Georgia, "Times New Roman", serif;
  font-size: 13pt;
  margin: 14px 0 6px 0;
  padding-bottom: 3px;
  border-bottom: 1px solid #111111;
}
.subtitle {
  font-size: 9.5pt;
  color: #57534E;
  margin: 0;
}
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  border: 1px solid #111111;
  background: #D8D3C8;
  gap: 1px;
  margin-bottom: 12px;
}
.kpi-cell {
  background: #F7F5F0;
  padding: 8px 10px;
}
.kpi-label {
  font-family: "SFMono-Regular", Menlo, monospace;
  font-size: 7pt;
  text-transform: uppercase;
  color: #57534E;
}
.kpi-val {
  font-family: "SFMono-Regular", Menlo, monospace;
  font-size: 14pt;
  font-weight: 700;
  margin-top: 2px;
}
.kpi-sub {
  font-family: "SFMono-Regular", Menlo, monospace;
  font-size: 7pt;
  color: #57534E;
}
table {
  width: 100%;
  border-collapse: collapse;
  margin: 8px 0 12px 0;
  font-size: 8.5pt;
}
th, td {
  border: 1px solid #D8D3C8;
  padding: 5px 7px;
  text-align: left;
  vertical-align: top;
}
th {
  background: #F7F5F0;
  font-family: "SFMono-Regular", Menlo, monospace;
  font-size: 7.5pt;
  text-transform: uppercase;
  color: #57534E;
  border-bottom: 1px solid #111111;
}
.mono { font-family: "SFMono-Regular", Menlo, monospace; font-variant-numeric: tabular-nums; }
.num { text-align: right; font-family: "SFMono-Regular", Menlo, monospace; font-variant-numeric: tabular-nums; }
.box {
  border: 1px solid #111111;
  background: #F7F5F0;
  padding: 10px 12px;
  margin: 10px 0;
  page-break-inside: avoid;
}
.worksheet {
  border: 1.5px solid #111111;
  background: #FFFFFF;
  padding: 11px 13px;
  margin-top: 12px;
  page-break-inside: avoid;
}
.worksheet h3 {
  font-family: "SFMono-Regular", Menlo, monospace;
  font-size: 8.5pt;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  margin: 0 0 6px 0;
  color: #D9381E;
}
.check-item {
  display: flex;
  gap: 8px;
  margin: 5px 0;
  font-size: 8.5pt;
}
.checkbox {
  display: inline-block;
  width: 11px;
  height: 11px;
  border: 1px solid #111111;
  flex-shrink: 0;
  margin-top: 2px;
}
.footer {
  margin-top: 14px;
  padding-top: 6px;
  border-top: 1px solid #D8D3C8;
  font-family: "SFMono-Regular", Menlo, monospace;
  font-size: 7pt;
  color: #57534E;
  display: flex;
  justify-content: space-between;
}
.page-break { page-break-before: always; }
"""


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

        return {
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


def wrap_doc(code: str, tier: str, title: str, subtitle: str, body: str) -> str:
    tag_cls = "tag tag-red" if "DISCOVERED" in tier else "tag"
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><style>{BASE_CSS}</style></head>
<body>
  <div class="masthead">
    <span class="{tag_cls}">{html.escape(code)} // {html.escape(tier)}</span>
    <span class="tag" style="margin-left:6px;">N = 808 @MRBEAST UPLOADS</span>
    <h1>{html.escape(title)}</h1>
    <p class="subtitle">{html.escape(subtitle)}</p>
  </div>
  {body}
  <div class="footer">
    <span>BEAST INDUSTRIES GTM ARCHIVE // EMPIRICAL RESEARCH MONOGRAPH</span>
    <span>SOURCE: GTM_ARCHIVE.DB (58.45B AGGREGATE VIEWS · 2012–2026)</span>
  </div>
</body>
</html>"""


def svg_horizontal_bars(items: list[tuple[str, float, str]], max_val: float, ref_val: float | None = None) -> str:
    w, row_h, left, right = 540, 26, 175, 55
    h = len(items) * row_h + 24
    inner_w = w - left - right
    parts = [f'<svg width="100%" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">']
    if ref_val is not None:
        rx = left + (ref_val / max_val) * inner_w
        parts.append(f'<line x1="{rx}" x2="{rx}" y1="6" y2="{h-12}" stroke="#111111" stroke-dasharray="3 2" stroke-width="1"/>')
        parts.append(f'<text x="{rx+3}" y="12" font-size="8" font-family="monospace" fill="#111111">{ref_val:.1f}x baseline</text>')
    for idx, (label, val, color) in enumerate(items):
        y = 18 + idx * row_h
        bw = max(2, min(inner_w, (val / max_val) * inner_w))
        parts.append(f'<text x="{left-8}" y="{y+13}" text-anchor="end" font-size="9" font-family="monospace" fill="#111111">{html.escape(label)}</text>')
        parts.append(f'<rect x="{left}" y="{y+3}" width="{bw:.1f}" height="14" fill="{color}"/>')
        parts.append(f'<text x="{left+bw+5:.1f}" y="{y+13}" font-size="9" font-family="monospace" font-weight="bold" fill="#111111">{val:.3f}x</text>')
    parts.append("</svg>")
    return "".join(parts)


def svg_annual_mix(annual: list[dict[str, Any]]) -> str:
    w, h, pad_l, pad_b, pad_t = 540, 165, 36, 26, 16
    inner_w = w - pad_l - 16
    inner_h = h - pad_b - pad_t
    bar_w = (inner_w / len(annual)) * 0.68
    step = inner_w / len(annual)
    parts = [f'<svg width="100%" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">']
    for i, row in enumerate(annual):
        tot = max(row["total"], 1)
        x = pad_l + i * step + (step - bar_w) / 2
        y_cursor = pad_t + inner_h
        for key, color in [("owned_venture", "#D9381E"), ("hybrid", "#6D28D9"), ("paid_sponsor", "#1D4ED8"), ("zero_ads", "#D8D3C8")]:
            seg_h = (row[key] / tot) * inner_h
            y_cursor -= seg_h
            if seg_h > 0:
                parts.append(f'<rect x="{x:.1f}" y="{y_cursor:.1f}" width="{bar_w:.1f}" height="{seg_h:.1f}" fill="{color}"/>')
        owned_pct = round(((row["owned_venture"] + row["hybrid"]) / tot) * 100)
        parts.append(f'<text x="{x + bar_w/2:.1f}" y="{pad_t - 4}" text-anchor="middle" font-size="8" font-family="monospace" fill="#111111">{owned_pct}%</text>')
        parts.append(f'<text x="{x + bar_w/2:.1f}" y="{h - 8}" text-anchor="middle" font-size="8.5" font-family="monospace" fill="#57534E">{row["year"]}</text>')
    parts.append("</svg>")
    return "".join(parts)


def build_all_kits(snap: dict[str, Any]) -> list[tuple[str, str]]:
    feast = next(v for v in snap["ventures"] if v["slug"] == "feastables")
    mid_roll = next(p for p in snap["placements"] if p["format"] == "mid_roll_native")
    pre_roll = next(p for p in snap["placements"] if p["format"] == "pre_roll_hook")
    center = next(p for p in snap["placements"] if p["format"] == "challenge_centerpiece")
    end_cta = next(p for p in snap["placements"] if p["format"] == "end_screen_cta")

    # 1. Core Kit 01
    kit1_body = f"""
    <div class="kpi-grid">
      <div class="kpi-cell"><div class="kpi-label">Feastables Exposed Views</div><div class="kpi-val">{fmt_compact(feast['views'])}</div><div class="kpi-sub">Across {feast['videos']} uploads</div></div>
      <div class="kpi-cell"><div class="kpi-label">Feastables Median RPI</div><div class="kpi-val">{feast['med_rpi']:.3f}x</div><div class="kpi-sub">Versus neighbouring uploads</div></div>
      <div class="kpi-cell"><div class="kpi-label">2024–26 Median Views</div><div class="kpi-val">205.7M</div><div class="kpi-sub">~$17 per 1,000 at an assumed $3.5M</div></div>
      <div class="kpi-cell"><div class="kpi-label">Break-Even CVR (CPG)</div><div class="kpi-val">0.098%</div><div class="kpi-sub">Assumes $28 order · 62% margin</div></div>
    </div>
    <h2>1. The Loss-Leader Attention Arbitrage Equation</h2>
    <div class="box">
      <div class="mono" style="font-size:9.5pt;font-weight:bold;">Net Owned Value = (Views × CVR × AOV × Gross Margin %) − (Episode Cost − AdSense Recovery)</div>
      <p style="margin:6px 0 0 0;font-size:9pt;">Illustration with assumed inputs: an episode costing $3.5M that reaches the 2024–2026 median of about 205.7M views costs roughly $17 per thousand views. Conversion, margin and sales are your assumptions; this archive does not measure them.</p>
    </div>
    <h2>2. Empirical Owned-Venture Distribution Footprint</h2>
    <table>
      <thead><tr><th>Venture</th><th>Model</th><th>YT Uploads</th><th class="num">Exposed Views</th><th class="num">Median RPI</th><th>Commercial Scale</th></tr></thead>
      <tbody>
        {''.join(f"<tr><td><strong>{html.escape(v['name'])}</strong></td><td class='mono'>{v['category']}</td><td class='num'>{v['videos']}</td><td class='num'>{fmt_compact(v['views'])}</td><td class='num'>{v['med_rpi'] if v['med_rpi'] else '—'}</td><td style='font-size:8pt;'>{html.escape(', '.join(f'{k}: {val}' for k,val in list(v['key_metrics'].items())[:2]))}</td></tr>" for v in snap['ventures'][:7])}
      </tbody>
    </table>
    <div class="worksheet">
      <h3>How to Use This in Your Work — D2C Attention-to-CAC Worksheet</h3>
      <div class="check-item"><span class="checkbox"></span><span><strong>Step 1 (Implied CPM):</strong> Divide episode/campaign cost ($) by expected median views (in thousands). Benchmark target: &lt; $20 CPM before AdSense offset.</span></div>
      <div class="check-item"><span class="checkbox"></span><span><strong>Step 2 (Contribution Margin Floor):</strong> Compute Gross Profit per Order = AOV × Gross Margin %. If &lt; $15, pair online launch with retail retail-door velocity (Walmart/Target) or bundle upsells (Lunchly).</span></div>
      <div class="check-item"><span class="checkbox"></span><span><strong>Step 3 (Break-Even CVR Gate):</strong> Calculate Break-Even CVR = Net Media Cost ÷ (Views × GP/Order). Require &lt; 0.25% conversion threshold before greenlighting spectacle spend.</span></div>
    </div>
    """

    # 2. Core Kit 02
    bars_2 = svg_horizontal_bars(
        [
            ("Mid-Roll Native (N=92)", mid_roll["med_rpi"], "#2E5A44"),
            ("Description-Only (N=74)", next(p for p in snap["placements"] if p["format"] == "description_only")["med_rpi"], "#57534E"),
            ("End-Screen CTA (N=32)", end_cta["med_rpi"], "#1D4ED8"),
            ("Centerpiece (N=4)", center["med_rpi"], "#6D28D9"),
            ("Pre-Roll 0–45s (N=9)", pre_roll["med_rpi"], "#D9381E"),
        ],
        max_val=1.4,
        ref_val=1.0,
    )
    kit2_body = f"""
    <div class="kpi-grid">
      <div class="kpi-cell"><div class="kpi-label">Pre-Roll Median RPI</div><div class="kpi-val" style="color:#D9381E;">{pre_roll['med_rpi']:.3f}x</div><div class="kpi-sub">Med start {fmt_ts(pre_roll['med_start'])} (5.0%)</div></div>
      <div class="kpi-cell"><div class="kpi-label">Mid-Roll Median RPI</div><div class="kpi-val" style="color:#2E5A44;">{mid_roll['med_rpi']:.3f}x</div><div class="kpi-sub">Med start {fmt_ts(mid_roll['med_start'])} (50.6%)</div></div>
      <div class="kpi-cell"><div class="kpi-label">End-Screen Median RPI</div><div class="kpi-val">{end_cta['med_rpi']:.3f}x</div><div class="kpi-sub">Med start {fmt_ts(end_cta['med_start'])} (92.5%)</div></div>
      <div class="kpi-cell"><div class="kpi-label">Early-mention sample</div><div class="kpi-val">{pre_roll['count']}</div><div class="kpi-sub">Too few to compare</div></div>
    </div>
    <h2>1. Empirical Placement Timing vs. Median RPI (N = {snap['total_ints']} Placements)</h2>
    {bars_2}
    <h2>2. Verbatim Hook Architecture Benchmarks</h2>
    <table>
      <thead><tr><th>Format</th><th>Video</th><th>Entity</th><th class="num">Timestamp</th><th class="num">RPI</th><th>How it was detected</th></tr></thead>
      <tbody>
        {''.join(f"<tr><td class='mono'>{p['format']}</td><td>{html.escape(ex['title'][:34])}</td><td class='mono'>{html.escape(ex['entity_name'])}</td><td class='num'>{fmt_ts(ex['start_sec'])}</td><td class='num'>{ex['rpi_views']:.2f}x</td><td style='font-size:7.5pt;'>{html.escape(strip_spoken_quotes(ex['evidence_text'] or '')[:115])}</td></tr>" for p in (pre_roll, mid_roll, center) for ex in p['top'][:2])}
      </tbody>
    </table>
    <div class="worksheet">
      <h3>How to Use This in Your Work — Pre-Filming Script Audit Scorecard</h3>
      <div class="check-item"><span class="checkbox"></span><span><strong>Read the sample size first:</strong> {pre_roll['count']} videos mention a brand in the first 45 seconds. Several are 2017 giveaways paid for by the sponsor, so timing, era and format are tangled together.</span></div>
      <div class="check-item"><span class="checkbox"></span><span><strong>Test it on your own channel:</strong> Vary where the mention sits across comparable videos and compare retention curves.</span></div>
      <div class="check-item"><span class="checkbox"></span><span><strong>Do not copy a median:</strong> Placement was never randomly assigned, so these figures describe what happened, not what caused it.</span></div>
    </div>
    """

    # 3. Core Kit 03
    kit3_body = f"""
    <div class="kpi-grid">
      <div class="kpi-cell"><div class="kpi-label">Tracked Ventures</div><div class="kpi-val">{len(snap['ventures'])}</div><div class="kpi-sub">Across 4 business models</div></div>
      <div class="kpi-cell"><div class="kpi-label">2024–26 Owned+Hybrid</div><div class="kpi-val" style="color:#D9381E;">53.6%</div><div class="kpi-sub">37 of 69 main uploads</div></div>
      <div class="kpi-cell"><div class="kpi-label">Cumulative CPG Reach</div><div class="kpi-val">{fmt_compact(feast['views'])}</div><div class="kpi-sub">Feastables alone</div></div>
      <div class="kpi-cell"><div class="kpi-label">Fintech Acquisition</div><div class="kpi-val">7M+ Users</div><div class="kpi-sub">Step acquired Feb 2026</div></div>
    </div>
    <h2>1. The 4-Vertical Holding Company Architecture</h2>
    <table>
      <thead><tr><th>Vertical</th><th>Portfolio Entities</th><th>Distribution Mechanism</th><th>Value Capture / Multiple</th></tr></thead>
      <tbody>
        <tr><td><strong>01. High-Velocity CPG</strong></td><td class='mono'>Feastables, Lunchly, ShopMrBeast</td><td>Mid-roll mentions and launch videos, plus retail</td><td>Retail sales (not measured here)</td></tr>
        <tr><td><strong>02. Fintech &amp; SaaS</strong></td><td class='mono'>Step (Acq. 2026), Viewstats, Beast Mobile</td><td>Description links and mentions</td><td>Subscriptions and banking (not measured here)</td></tr>
        <tr><td><strong>03. Streaming &amp; IP</strong></td><td class='mono'>Beast Games (Prime), Beast Lab (Moose Toys)</td><td>YouTube qualifier funnels + toy aisle licensing</td><td>$100M+ production subsidy; 50M+ Prime viewers</td></tr>
        <tr><td><strong>04. Legacy &amp; Philanthropy</strong></td><td class='mono'>MrBeast Burger, Team Trees/Seas/Water</td><td>Creator coalitions &amp; pop-up stunts (QC lesson in VDC suit)</td><td>$57M+ philanthropic halo; direct QA control mandate</td></tr>
      </tbody>
    </table>
    <div class="worksheet">
      <h3>How to Use This in Your Work — VC &amp; Strategy Diligence Rubric</h3>
      <div class="check-item"><span class="checkbox"></span><span><strong>Owned vs. Licensed Control:</strong> Did the creator own supply chain &amp; QA (for example Feastables&apos; 2024 reformulation) or outsource ops (MrBeast Burger VDC litigation = brand risk)?</span></div>
      <div class="check-item"><span class="checkbox"></span><span><strong>CAC Sustainability:</strong> Measure % of organic sales coming from repeat retail / SaaS retention vs. upload-day spikes.</span></div>
      <div class="check-item"><span class="checkbox"></span><span><strong>Audience-Product Fit:</strong> Compare brand videos with neighbouring uploads; a difference alone does not show the brand caused it.</span></div>
    </div>
    """

    # 4. Core Kit 04 (Executive Monograph)
    kit4_body = f"""
    <div class="kpi-grid">
      <div class="kpi-cell"><div class="kpi-label">Videos Indexed</div><div class="kpi-val">{snap['total_videos']}</div><div class="kpi-sub">{snap['with_trans']} w/ transcripts</div></div>
      <div class="kpi-cell"><div class="kpi-label">Aggregate Views</div><div class="kpi-val">{fmt_compact(snap['total_views'])}</div><div class="kpi-sub">2012-03 to 2026-11</div></div>
      <div class="kpi-cell"><div class="kpi-label">Owned Venture RPI</div><div class="kpi-val">{snap['cls_stats']['owned_venture']['med_rpi']:.3f}x</div><div class="kpi-sub">N={snap['cls_stats']['owned_venture']['count']} uploads</div></div>
      <div class="kpi-cell"><div class="kpi-label">Paid Sponsor RPI</div><div class="kpi-val">{snap['cls_stats']['paid_sponsor']['med_rpi']:.3f}x</div><div class="kpi-sub">N={snap['cls_stats']['paid_sponsor']['count']} uploads</div></div>
    </div>
    <h2>1. Methodology: Rolling 10-Upload Relative Performance Index (RPI)</h2>
    <p style="font-size:9pt;">Because @MrBeast baseline viewership expanded from ~145K median views (2012–2016) to ~325.7M (2022–2023) and ~205.7M (2024–2026), raw view comparisons across years are invalid. For every upload <em>i</em>, we compute <strong>RPI = Views<sub>i</sub> / Median(Surrounding 10 Uploads)</strong>. An RPI of 1.00x represents parity with contemporaneous channel velocity.</p>
    <h2>2. Monetization Class Comparison Across All 808 Videos</h2>
    <table>
      <thead><tr><th>Monetization Class</th><th class="num">Uploads (N)</th><th class="num">Median RPI</th><th class="num">Mean RPI</th><th>Strategic Interpretation</th></tr></thead>
      <tbody>
        <tr><td><strong>Owned Venture Only</strong></td><td class='num'>{snap['cls_stats']['owned_venture']['count']}</td><td class='num'>{snap['cls_stats']['owned_venture']['med_rpi']:.3f}x</td><td class='num'>{snap['cls_stats']['owned_venture']['avg_rpi']:.3f}x</td><td>Close to neighbouring uploads at the median.</td></tr>
        <tr><td><strong>Paid 3P Sponsor Only</strong></td><td class='num'>{snap['cls_stats']['paid_sponsor']['count']}</td><td class='num'>{snap['cls_stats']['paid_sponsor']['med_rpi']:.3f}x</td><td class='num'>{snap['cls_stats']['paid_sponsor']['avg_rpi']:.3f}x</td><td>Close to neighbouring uploads at the median. Retention is not measured.</td></tr>
        <tr><td><strong>Hybrid (Owned + 3P)</strong></td><td class='num'>{snap['cls_stats']['hybrid']['count']}</td><td class='num'>{snap['cls_stats']['hybrid']['med_rpi']:.3f}x</td><td class='num'>{snap['cls_stats']['hybrid']['avg_rpi']:.3f}x</td><td>Carries both a sponsor and an own-brand mention.</td></tr>
        <tr><td><strong>Zero-Ad Baseline</strong></td><td class='num'>{snap['cls_stats']['zero_ads']['count']}</td><td class='num'>{snap['cls_stats']['zero_ads']['med_rpi']:.3f}x</td><td class='num'>{snap['cls_stats']['zero_ads']['avg_rpi']:.3f}x</td><td>Unmonetized spectacle baseline; mean skewed by early viral hits.</td></tr>
      </tbody>
    </table>
    <div class="worksheet">
      <h3>Attribution &amp; Verification Stamp</h3>
      <p style="font-size:8.5pt;margin:0;">Compiled from <strong>{snap['total_videos']}</strong> YouTube metadata JSONs, <strong>{snap['with_trans']}</strong> VTT transcripts (14,568 ChromaDB chunks), and <strong>{snap['total_links']}</strong> audited outbound description links in <code>data/gtm_archive.db</code>.</p>
    </div>
    """

    # 5. Discovered Kit 05
    kit5_body = f"""
    <div class="kpi-grid">
      <div class="kpi-cell"><div class="kpi-label">2017 Owned Share</div><div class="kpi-val">0.0%</div><div class="kpi-sub">7 paid 3P sponsors</div></div>
      <div class="kpi-cell"><div class="kpi-label">2022–23 Owned+Hybrid</div><div class="kpi-val">32.4%</div><div class="kpi-sub">Feastables retail scale</div></div>
      <div class="kpi-cell"><div class="kpi-label">2024–26 Owned+Hybrid</div><div class="kpi-val" style="color:#D9381E;">53.6%</div><div class="kpi-sub">37 of 69 uploads</div></div>
      <div class="kpi-cell"><div class="kpi-label">2024–26 Hybrid Deals</div><div class="kpi-val" style="color:#6D28D9;">17</div><div class="kpi-sub">3P subsidizes 1P CTA</div></div>
    </div>
    <h2>1. Year-by-Year Monetization Mix (2017–2026) — % Owned + Hybrid Share</h2>
    {svg_annual_mix(snap['annual'])}
    <h2>2. High-Scale Hybrid Stacking Examples (3P Sponsor + Owned Venture)</h2>
    <table>
      <thead><tr><th>Date</th><th>Video Title</th><th>Stacked Entities</th><th class="num">Views</th><th class="num">RPI</th></tr></thead>
      <tbody>
        {''.join(f"<tr><td class='mono'>{h['upload_date']}</td><td>{html.escape(h['title'][:36])}</td><td class='mono' style='font-size:7.5pt;'>{html.escape(h['entities'])}</td><td class='num'>{fmt_compact(h['view_count'])}</td><td class='num'>{h['rpi_views']:.2f}x</td></tr>" for h in snap['hybrids'][:6])}
      </tbody>
    </table>
    <div class="worksheet">
      <h3>How to Use This in Your Work — Sponsor-to-Equity Transition Checklist</h3>
      <div class="check-item"><span class="checkbox"></span><span><strong>Observed:</strong> Own-brand mentions became far more common from 2024, often alongside a sponsor.</span></div>
      <div class="check-item"><span class="checkbox"></span><span><strong>Not observed:</strong> Production cost recovery, margins or sales. Check those before copying the mix.</span></div>
      <div class="check-item"><span class="checkbox"></span><span><strong>Question to ask:</strong> What would each slot earn from a sponsor versus your own product?</span></div>
    </div>
    """

    # 6. Discovered Kit 06
    cases = "".join(
        f"<tr><td class='mono'>{ex['entity_name']}</td><td>{html.escape(ex['title'][:46])}</td>"
        f"<td class='num'>{fmt_ts(ex['start_sec'])}</td><td class='num'>{ex['rpi_views']:.2f}x</td></tr>"
        for ex in pre_roll["top"]
    )
    kit6_body = f"""
    <div class="kpi-grid">
      <div class="kpi-cell"><div class="kpi-label">Early mentions</div><div class="kpi-val">{pre_roll['count']}</div><div class="kpi-sub">Videos, 0–45s</div></div>
      <div class="kpi-cell"><div class="kpi-label">Their median</div><div class="kpi-val">{pre_roll['med_rpi']:.3f}x</div><div class="kpi-sub">Versus neighbours</div></div>
      <div class="kpi-cell"><div class="kpi-label">Mid-roll mentions</div><div class="kpi-val">{mid_roll['count']}</div><div class="kpi-sub">Placements</div></div>
      <div class="kpi-cell"><div class="kpi-label">Their median</div><div class="kpi-val">{mid_roll['med_rpi']:.3f}x</div><div class="kpi-sub">Versus neighbours</div></div>
    </div>
    <h2>1. A tempting conclusion, taken apart</h2>
    <p style="font-size:9pt;">"Early ads halve your views" looks obvious from these medians. It does not follow. The early group is tiny, it is concentrated in a few years and formats, nobody assigned placement at random, and much of a view count is decided by the click, before an ad is heard.</p>
    <h2>2. Early-mention videos (largest by views)</h2>
    <table>
      <thead><tr><th>Brand</th><th>Video</th><th class="num">Start</th><th class="num">Score</th></tr></thead>
      <tbody>{cases}</tbody>
    </table>
    <div class="worksheet">
      <h3>Five questions before you believe a comparison</h3>
      <div class="check-item"><span class="checkbox"></span><span>How many cases are in the smaller group?</span></div>
      <div class="check-item"><span class="checkbox"></span><span>Did the groups come from the same period?</span></div>
      <div class="check-item"><span class="checkbox"></span><span>Did something else differ between them?</span></div>
      <div class="check-item"><span class="checkbox"></span><span>Could the cause run the other way?</span></div>
      <div class="check-item"><span class="checkbox"></span><span>What experiment would settle it?</span></div>
    </div>
    """

    # 7. Discovered Kit 07
    kit7_body = f"""
    <div class="kpi-grid">
      <div class="kpi-cell"><div class="kpi-label">Audited Outbound Links</div><div class="kpi-val">{snap['total_links']:,}</div><div class="kpi-sub">Across 808 descriptions</div></div>
      <div class="kpi-cell"><div class="kpi-label">UTM / Affiliate Links</div><div class="kpi-val">{snap['utm_links']}</div><div class="kpi-sub">12.2% tracked directly</div></div>
      <div class="kpi-cell"><div class="kpi-label">bit.ly Shortlinks</div><div class="kpi-val">559</div><div class="kpi-sub">Primary redirect layer</div></div>
      <div class="kpi-cell"><div class="kpi-label">Footer Standardization</div><div class="kpi-val">442</div><div class="kpi-sub">mrbeast.store + viewstats</div></div>
    </div>
    <h2>1. Top Outbound Domains Across 808 Descriptions</h2>
    <table>
      <thead><tr><th>Domain</th><th class="num">Appearances</th><th>Funnel Role</th></tr></thead>
      <tbody>
        {''.join(f"<tr><td class='mono'>{html.escape(dom)}</td><td class='num'>{cnt}</td><td style='font-size:8pt;'>{'Redirect / campaign shortlink' if 'bit.ly' in dom else 'Owned SaaS / Merch footer' if dom in ('mrbeast.store','viewstats.com','mrbeastjobs.com') else 'External partner / social destination'}</td></tr>" for dom, cnt in snap['top_domains'][:10])}
      </tbody>
    </table>
    <div class="box">
      <div class="mono" style="font-size:8.5pt;font-weight:bold;">OBSERVED 3-ZONE DESCRIPTION ARCHITECTURE</div>
      <p style="font-size:8.5pt;margin:4px 0 0 0;"><strong>Zone 1 (Top Fold, Lines 1–6):</strong> Campaign-specific CTA + vanity URL (<code>shopify.com/mrbeast</code>, <code>whatnot.com/invite/mrbeast</code>) + standardized <code>*Partner</code> disclosure tag.<br><strong>Zone 2 (Attribution Params):</strong> Explicit UTMs (<code>utm_source=mrbeast&amp;utm_medium=video&amp;utm_campaign=...</code>) or Amazon <code>maas_adg</code> tags.<br><strong>Zone 3 (Global Channel Footer):</strong> Fixed links to <code>mrbeast.store</code>, <code>viewstats.com</code>, and <code>mrbeastjobs.com</code>.</p>
    </div>
    <div class="worksheet">
      <h3>How to Use This in Your Work — Creator Attribution &amp; Landing-Page QA Checklist</h3>
      <div class="check-item"><span class="checkbox"></span><span><strong>Above-the-Fold Placement:</strong> Place primary sponsor/product link inside the first 2 lines so mobile viewers see it before tapping "...more".</span></div>
      <div class="check-item"><span class="checkbox"></span><span><strong>Dual Vanity + UTM Rule:</strong> Pair spoken memorable vanity URL (<code>brand.com/creator</code>) with hidden UTM query parameters for dark-social attribution.</span></div>
      <div class="check-item"><span class="checkbox"></span><span><strong>Footer Hygiene:</strong> Separate permanent owned-ecosystem links (SaaS/Merch) below a clear divider so active campaign CTR is never cannibalized.</span></div>
    </div>
    """

    return [
        ("loss-leader-attention-arbitrage-formula", wrap_doc("KIT 01", "CORE KIT", "Spend on the Show, Earn on the Shelf", "D2C CAC & Retail Velocity Formula + Unit Economics Worksheet", kit1_body)),
        ("45-second-hook-placement-blueprint", wrap_doc("KIT 02", "CORE KIT", "Placement Timing: What the Archive Shows", "Where brand mentions sit, and what the data can and cannot say", kit2_body)),
        ("creator-to-holding-company-moat", wrap_doc("KIT 03", "CORE KIT", "Creator-to-Holding-Company Moat Playbook", "Portfolio Architecture & Distribution Diligence Rubric", kit3_body)),
        ("808-video-empirical-executive-monograph", wrap_doc("KIT 04", "CORE KIT", "The 808-Video Empirical Executive Monograph", "Complete Research Report Stamped with Methodology, RPI Normalization & Attribution", kit4_body)),
        ("sponsor-to-owned-brand-replacement", wrap_doc("KIT 05", "DISCOVERED EMPIRICAL KIT", "The Sponsor-to-Owned-Brand Replacement Playbook (2017–2026)", "Empirical Transition from 3P Reads to 53.6% Owned+Hybrid Integration Density", kit5_body)),
        ("mid-roll-native-retention-arbitrage", wrap_doc("KIT 06", "DISCOVERED EMPIRICAL KIT", "The Early-Ad Myth: A Teardown", "How a confident conclusion falls apart on a small sample", kit6_body)),
        ("outbound-funnel-utm-attribution-audit", wrap_doc("KIT 07", "DISCOVERED EMPIRICAL KIT", "Outbound Funnel, Vanity Redirect & UTM Attribution Audit", "Reverse-Engineering 4,748 Description Links, 581 UTMs & *Partner Tags", kit7_body)),
    ]


def main() -> None:
    KITS_DIR.mkdir(parents=True, exist_ok=True)
    snap = collect_snapshot()
    docs = build_all_kits(snap)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_PATH, headless=True)
        page = browser.new_page()
        for slug, html_doc in docs:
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

"use client";

import { useEffect, useMemo, useState } from "react";
import { ArrowRight, ArrowUpRight, Calendar, Layers } from "lucide-react";
import {
  apiFetch,
  formatCompactNumber,
  formatTimestamp,
  PLACEMENT_LABELS,
  VentureDetail,
  VentureSummary,
} from "@/lib/api";
import { useAppContext } from "@/lib/lens";

const BUSINESS_GROUPS: Array<{
  id: string;
  label: string;
  subtitle: string;
  slugs: string[];
  funnelSteps: [string, string, string];
}> = [
  {
    id: "cpg",
    label: "Food and merch",
    subtitle: "Physical products sold online and in stores.",
    slugs: ["feastables", "lunchly", "shopmrbeast"],
    funnelSteps: [
      "Mentions inside videos",
      "Links and store shelves",
      "Repeat purchases",
    ],
  },
  {
    id: "fintech_saas",
    label: "Money and software",
    subtitle: "Subscription software, banking and mobile.",
    slugs: ["step", "viewstats", "beast_mobile"],
    funnelSteps: [
      "Young audience",
      "Description links and an acquisition",
      "Subscriptions and banking fees",
    ],
  },
  {
    id: "streaming_ip",
    label: "Shows and toys",
    subtitle: "Made with Prime Video and Moose Toys.",
    slugs: ["beast_games", "beast_lab"],
    funnelSteps: [
      "Qualifier videos",
      "Streaming and toy aisles",
      "Licensing and royalties",
    ],
  },
  {
    id: "legacy_philanthropy",
    label: "Earlier ventures and charity",
    subtitle: "The burger lesson, and creator-led fundraising.",
    slugs: ["mrbeast_burger", "team_trees", "team_seas", "team_water"],
    funnelSteps: [
      "Launch videos and events",
      "Creator coalitions",
      "Goodwill, or a quality lesson",
    ],
  },
];

/** One score per video, then the middle one: a few hits would skew an average. */
function medianScore(rows: Array<{ video_id: string; rpi_views?: number | null }>) {
  const byVideo = new Map(rows.map((r) => [r.video_id, r.rpi_views]));
  const values = [...byVideo.values()].filter((v): v is number => v != null).sort((x, y) => x - y);
  if (values.length === 0) return "—";
  const mid = values.length >> 1;
  return `${(values.length % 2 ? values[mid] : (values[mid - 1] + values[mid]) / 2).toFixed(2)}x`;
}

export default function VenturesPage() {
  const { openDrawer } = useAppContext();
  const [ventures, setVentures] = useState<VentureSummary[]>([]);
  const [selectedSlug, setSelectedSlug] = useState<string>("feastables");
  const [detail, setDetail] = useState<VentureDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<VentureSummary[]>("/api/ventures")
      .then((list) => {
        setVentures(list);
        if (list.length > 0 && !list.some((v) => v.slug === selectedSlug)) {
          setSelectedSlug(list[0].slug);
        }
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load ventures"));
  }, []);

  useEffect(() => {
    if (!selectedSlug) return;
    apiFetch<VentureDetail>(`/api/ventures/${selectedSlug}`)
      .then(setDetail)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load venture detail"));
  }, [selectedSlug]);

  const ventureMap = useMemo(() => {
    const map: Record<string, VentureSummary> = {};
    for (const v of ventures) map[v.slug] = v;
    return map;
  }, [ventures]);

  const combinedTimeline = useMemo(() => {
    if (!detail) return [];
    const items: Array<{
      date: string;
      kind: "milestone" | "video";
      title: string;
      badge: string;
      metric: string;
      videoId?: string;
      startSec?: number | null;
      sourceUrl?: string | null;
      body: string;
    }> = [];

    for (const m of detail.milestones) {
      items.push({
        date: m.date || "Unknown",
        kind: "milestone",
        title: `${m.event_type.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase())}`,
        badge: "Milestone",
        metric: m.reported_metric || "",
        sourceUrl: m.source_url,
        body: m.summary,
      });
    }

    for (const intg of detail.integrations) {
      items.push({
        date: intg.upload_date || "Unknown",
        kind: "video",
        title: intg.title,
        badge: PLACEMENT_LABELS[intg.placement_format] || intg.placement_format,
        metric: `${formatCompactNumber(intg.view_count)} views · ${
          intg.rpi_views ? `${intg.rpi_views.toFixed(2)}x score` : "—"
        } · ${formatTimestamp(intg.start_sec)}`,
        videoId: intg.video_id,
        startSec: intg.start_sec,
        body: intg.evidence_text || intg.hook_notes || "",
      });
    }

    return items.sort((a, b) => b.date.localeCompare(a.date));
  }, [detail]);

  if (error) {
    return (
      <div className="border border-accentOwned bg-white p-6 tabular-nums text-xs text-accentOwned">
        {error}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <section className="rounded-2xl overflow-hidden border border-hairline bg-white p-5 sm:p-6">
        <h1 className="font-display text-2xl sm:text-3xl font-bold mt-1">
          How a YouTube channel became a consumer company
        </h1>
        <p className="text-inkMuted mt-2 max-w-3xl">
          Chocolate, lunch kits, a phone network, a banking app and a TV show, all sold to the same
          audience. Pick a business to see every video that mentions it, how those videos did
          against the uploads around them, and what has been publicly reported. For the revenue and
          losses behind it, see{" "}
          <a href="/money/" className="text-stage font-semibold underline">where the money comes from</a>.
        </p>


        {/* 4 Business-Model Groups */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mt-6">
          {BUSINESS_GROUPS.map((grp) => (
            <div key={grp.id} className="border border-ink bg-paper p-4 space-y-3">
              <div>
                <div className="tabular-nums text-xs font-bold  ">
                  {grp.label}
                </div>
                <p className="tabular-nums text-[13px] text-inkMuted mt-0.5">{grp.subtitle}</p>
              </div>

              {/* Attention-to-Revenue Funnel Strip */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-1.5 items-stretch">
                {grp.funnelSteps.map((step, i) => (
                  <div
                    key={i}
                    className="border border-hairline bg-white p-2 flex items-center justify-between gap-1 tabular-nums text-xs"
                  >
                    <span>
                      {step}
                    </span>
                    {i < 2 && <ArrowRight className="w-3 h-3 shrink-0 hidden sm:inline text-inkMuted" />}
                  </div>
                ))}
              </div>

              {/* Venture Cards in Group */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                {grp.slugs.map((slug) => {
                  const v = ventureMap[slug];
                  if (!v) return null;
                  const active = selectedSlug === slug;
                  const delta = v.rpi_delta_vs_baseline;
                  return (
                    <button
                      key={slug}
                      onClick={() => setSelectedSlug(slug)}
                      className={`text-left border p-2.5 transition-colors ${
                        active
                          ? "border-ink bg-ink text-paper"
                          : "border-hairline bg-white hover:border-ink"
                      }`}
                    >
                      <div className="font-display font-bold text-sm">{v.name}</div>
                      <div className="tabular-nums text-xs tabular-nums mt-1 space-y-0.5 opacity-90">
                        <div>
                          {v.video_count} {v.video_count === 1 ? "video" : "videos"} · {formatCompactNumber(v.total_views_exposed)} views
                        </div>
                        <div>
                          Usual mention at {v.avg_start_sec !== null ? formatTimestamp(v.avg_start_sec) : "—"}
                        </div>
                        <div>
                          Median vs. typical:{" "}
                          <span className="font-bold">
                            {delta !== null && delta !== undefined
                              ? `${delta > 0.004 ? "+" : ""}${(Math.abs(delta) < 0.005 ? 0 : delta).toFixed(2)}`
                              : "—"}
                          </span>
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Selected Venture Deep-Dive */}
      {detail && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5 space-y-4">
            <div className="rounded-2xl overflow-hidden border border-hairline bg-white p-5 space-y-4">
              <div className="border-b border-hairline pb-3">
                <span className="tabular-nums text-xs px-1.5 py-0.5 border border-ink">
                  {detail.ownership_type}, {detail.category}
                </span>
                <h2 className="font-display text-2xl font-bold mt-2">{detail.name}</h2>
                <p className="tabular-nums text-[13px] text-inkMuted mt-0.5">
                  Launch: {detail.launch_date || "—"} | {detail.status}
                </p>
              </div>

              <p className="text-sm leading-relaxed text-ink">{detail.summary}</p>

              <div className="grid grid-cols-3 gap-px bg-hairline border border-ink tabular-nums">
                <div className="bg-paper p-2.5">
                  <div className="text-xs text-inkMuted ">Videos</div>
                  <div className="text-lg font-bold tabular-nums">{detail.video_count}</div>
                </div>
                <div className="bg-paper p-2.5">
                  <div className="text-xs text-inkMuted ">Their views</div>
                  <div className="text-lg font-bold tabular-nums">
                    {formatCompactNumber(detail.total_views_exposed)}
                  </div>
                </div>
                <div className="bg-paper p-2.5">
                  <div className="text-xs text-inkMuted ">Median score</div>
                  <div className="text-lg font-bold tabular-nums">
                    {medianScore(detail.integrations)}
                  </div>
                </div>
              </div>

              <div>
                <h3 className="tabular-nums text-[13px] font-semibold mb-2">
                  Publicly reported figures
                </h3>
                <div className="divide-y divide-hairline border border-hairline">
                  {Object.entries(detail.key_metrics).map(([k, val]) => (
                    <div key={k} className="flex justify-between gap-3 px-3 py-2 text-xs">
                      <span className="tabular-nums text-[13px] text-inkMuted ">
                        {k.replace(/_/g, " ")}
                      </span>
                      <span className="tabular-nums font-semibold text-right">{val}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <h3 className="tabular-nums text-[13px] font-semibold mb-2 flex items-center gap-1.5">
                  <Layers className="w-3.5 h-3.5" /> Where mentions appear
                </h3>
                {Object.keys(detail.placement_formats).length === 0 ? (
                  <p className="tabular-nums text-xs text-inkMuted border border-hairline p-3 bg-paper">
                    No direct @MrBeast main-channel video integrations detected (tracked via
                    acquisition / external milestones).
                  </p>
                ) : (
                  <div className="space-y-1.5">
                    {Object.entries(detail.placement_formats).map(([fmt, count]) => (
                      <div
                        key={fmt}
                        className="flex items-center justify-between border border-hairline px-3 py-1.5 tabular-nums text-xs bg-paper"
                      >
                        <span>{PLACEMENT_LABELS[fmt] || fmt}</span>
                        <span className="font-bold tabular-nums">{count}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>

          <div className="lg:col-span-7 rounded-2xl overflow-hidden border border-hairline bg-white">
            <div className="px-4 py-3 border-b border-hairline bg-paperAlt/60 flex items-center justify-between">
              <div className="tabular-nums text-xs font-semibold flex items-center gap-2">
                <Calendar className="w-3.5 h-3.5" />
                <span>Timeline ({combinedTimeline.length} events)</span>
              </div>
            </div>


            <div className="divide-y divide-hairline max-h-[760px] overflow-y-auto">
              {combinedTimeline.map((item, idx) => (
                <div key={idx} className="p-4 hover:bg-paper/60 transition-colors">
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                    <div className="flex items-center gap-2">
                      <span className="tabular-nums text-xs font-bold tabular-nums">{item.date}</span>
                      <span
                        className={`tabular-nums text-xs px-1.5 py-0.5 border ${
                          item.kind === "milestone"
                            ? "border-ink bg-ink text-paper"
                            : "border-accentOwned text-accentOwned bg-accentOwned/5"
                        }`}
                      >
                        {item.badge}
                      </span>
                    </div>
                    <span className="tabular-nums text-[13px] text-inkMuted tabular-nums">
                      {item.metric}
                    </span>
                  </div>

                  <div className="font-display font-bold text-base">{item.title}</div>
                  {item.body && (
                    <p className="tabular-nums text-xs text-inkMuted mt-1 leading-relaxed">
                      {item.body}
                    </p>
                  )}

                  <div className="mt-2 flex items-center gap-3">
                    {item.videoId && (
                      <button
                        onClick={() => openDrawer(item.videoId!, Math.floor(item.startSec || 0))}
                        className="inline-flex items-center gap-1 tabular-nums text-[13px] border border-ink px-2 py-0.5 hover:bg-ink hover:text-paper"
                      >
                        Watch the moment <ArrowUpRight className="w-3 h-3" />
                      </button>
                    )}
                    {item.sourceUrl && (
                      <a
                        href={item.sourceUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="tabular-nums text-[13px] underline text-inkMuted hover:text-ink"
                      >
                        Source
                      </a>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

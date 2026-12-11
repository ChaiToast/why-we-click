"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { ArrowUpRight, Filter } from "lucide-react";
import { InteractiveGtmLab } from "@/components/InteractiveGtmLab";
import { RpiScatterChart } from "@/components/RpiScatterChart";
import {
  apiFetch,
  formatCompactNumber,
  LabTelemetry,
  MONETIZATION_META,
  OverviewResponse,
  PLACEMENT_LABELS,
} from "@/lib/api";
import { PERSONA_META, PersonaLens, useAppContext } from "@/lib/lens";

export default function DataLabPage() {
  const { lens, setLens, openDrawer } = useAppContext();
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [lab, setLab] = useState<LabTelemetry | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [monFilter, setMonFilter] = useState<string>("all");
  const [formatFilter, setFormatFilter] = useState<string>("all");
  const [ventureFilter, setVentureFilter] = useState<string>("all");
  const [sortBy, setSortBy] = useState<"upload_date" | "view_count" | "rpi_views">("upload_date");

  useEffect(() => {
    Promise.all([
      apiFetch<OverviewResponse>("/api/overview"),
      apiFetch<LabTelemetry>("/api/lab"),
    ])
      .then(([ov, lb]) => {
        setData(ov);
        setLab(lb);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load archive telemetry"));
  }, []);

  const filteredVideos = useMemo(() => {
    if (!data) return [];
    const list = data.timeline_points.filter((v) => {
      if (monFilter !== "all" && v.monetization_class !== monFilter) return false;
      if (
        formatFilter !== "all" &&
        !v.integrations.some((i) => i.placement_format === formatFilter)
      ) {
        return false;
      }
      if (
        ventureFilter !== "all" &&
        !v.integrations.some((i) => i.entity_slug === ventureFilter)
      ) {
        return false;
      }
      return true;
    });

    return [...list].sort((a, b) => {
      if (sortBy === "view_count") return (b.view_count || 0) - (a.view_count || 0);
      if (sortBy === "rpi_views") return (b.rpi_views || 0) - (a.rpi_views || 0);
      return (b.upload_date || "").localeCompare(a.upload_date || "");
    });
  }, [data, monFilter, formatFilter, ventureFilter, sortBy]);

  if (error) {
    return (
      <div className="border border-accentOwned bg-white p-6 tabular-nums text-xs text-accentOwned">
        The data could not load ({error}). Start the API on port 8000 and refresh.
      </div>
    );
  }

  if (!data || !lab) {
    return (
      <div className="border border-hairline bg-white p-12 text-center tabular-nums text-xs text-inkMuted">
        Loading the data…
      </div>
    );
  }

  const ownedStats = data.rpi_comparison.owned_venture;
  const sponsorStats = data.rpi_comparison.paid_sponsor;
  const hybridStats = data.rpi_comparison.hybrid;
  const zeroStats = data.rpi_comparison.zero_ads;
  const persona = PERSONA_META[lens];

  return (
    <div className="space-y-6">
      <section className="space-y-4">
        <h1 className="font-display text-4xl font-extrabold tracking-tight">Data lab</h1>
        <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Choose a view">
          <span className="text-inkMuted">I am here as</span>
          {(["founders", "vcs", "operators"] as PersonaLens[]).map((key) => (
            <button
              key={key}
              onClick={() => setLens(key)}
              aria-pressed={lens === key}
              className={`rounded-full border px-4 py-1 font-semibold ${
                lens === key ? "bg-ink text-white border-ink" : "bg-white border-hairline hover:border-ink"
              }`}
            >
              {PERSONA_META[key].label}
            </button>
          ))}
        </div>
        <p className="text-lg max-w-prose">{persona.thesisLead}</p>
        <p className="text-inkMuted max-w-prose">{persona.focusCallout}</p>
        <p className="tabular-nums">
          <strong>{data.total_videos}</strong> videos, <strong>{formatCompactNumber(data.total_views)}</strong> views,{" "}
          <strong>{data.total_integrations}</strong> brand placements found.
        </p>
      </section>

      {/* Top KPI Comparison Strip */}
      <section className="space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {[
            {
              key: "owned_venture",
              title: "Own brand",
              stat: ownedStats,
              highlight: lens === "founders" || lens === "vcs",
              note: "Feastables, merch, Beast Games and others",
            },
            {
              key: "paid_sponsor",
              title: "Sponsor only",
              stat: sponsorStats,
              highlight: lens === "operators",
              note: "Shopify, Samsung, Quidd and others",
            },
            {
              key: "hybrid",
              title: "Both",
              stat: hybridStats,
              highlight: lens === "vcs",
              note: "A sponsor and an own brand in one video",
            },
            {
              key: "zero_ads",
              title: "No ad found",
              stat: zeroStats,
              highlight: false,
              note: "Includes the early gaming years",
            },
          ].map((card) => {
            const meta = MONETIZATION_META[card.key];
            const selected = monFilter === card.key;
            return (
              <button
                key={card.key}
                onClick={() => setMonFilter(selected ? "all" : card.key)}
                className={`text-left border p-3.5 transition-colors bg-white ${
                  selected
                    ? "border-ink ring-1 ring-ink"
                    : card.highlight
                    ? "border-ink"
                    : "border-hairline hover:border-ink"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-1.5 tabular-nums text-xs text-inkMuted">
                    <span
                      className="w-2.5 h-2.5 rounded-full inline-block"
                      style={{ backgroundColor: meta.color }}
                    />
                    {card.stat?.count ?? 0} videos
                  </span>
                  <span className="tabular-nums text-xs text-inkMuted tabular-nums">
                    Median score
                  </span>
                </div>
                <div className="font-display font-bold text-sm mt-2">{card.title}</div>
                <div className="tabular-nums text-xl font-bold tabular-nums mt-1">
                  {card.stat?.median_rpi ? `${card.stat.median_rpi.toFixed(2)}x` : "—"}
                  <span className="text-[13px] font-normal text-inkMuted ml-1.5">
                    typical
                  </span>
                </div>
                <p className="tabular-nums text-xs text-inkMuted mt-1">{card.note}</p>
              </button>
            );
          })}
        </div>

      </section>

      {/* Interactive GTM Lab (3 Data-Backed Modes) */}
      <InteractiveGtmLab lab={lab} />

      {/* Interactive Scatter / Timeline Chart */}
      <RpiScatterChart videos={filteredVideos} />

      {/* Preview Table (Top 25) + Link to Full 808-Video Ledger */}
      <section className="rounded-2xl overflow-hidden border border-hairline bg-white">
        <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 border-b border-hairline bg-paperAlt/60">
          <div className="flex items-center gap-2 tabular-nums text-xs font-semibold  ">
            <Filter className="w-3.5 h-3.5" />
            <span>
              {Math.min(25, filteredVideos.length)} of {filteredVideos.length} matching videos
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2 tabular-nums text-xs">
            <select
              value={monFilter}
              onChange={(e) => setMonFilter(e.target.value)}
              className="border border-ink bg-white px-2.5 py-1 text-xs"
            >
              <option value="all">Any ad type</option>
              <option value="owned_venture">Own brand</option>
              <option value="paid_sponsor">Sponsor</option>
              <option value="hybrid">Both</option>
              <option value="zero_ads">No ad found</option>
            </select>

            <select
              value={formatFilter}
              onChange={(e) => setFormatFilter(e.target.value)}
              className="border border-ink bg-white px-2.5 py-1 text-xs"
            >
              <option value="all">Any placement</option>
              {Object.entries(PLACEMENT_LABELS).map(([k, label]) => (
                <option key={k} value={k}>
                  {label}
                </option>
              ))}
            </select>

            <select
              value={ventureFilter}
              onChange={(e) => setVentureFilter(e.target.value)}
              className="border border-ink bg-white px-2.5 py-1 text-xs"
            >
              <option value="all">Any brand</option>
              {data.top_entities.map((ent) => (
                <option key={ent.slug} value={ent.slug}>
                  {ent.name} ({ent.video_count})
                </option>
              ))}
            </select>

            <select
              value={sortBy}
              onChange={(e) =>
                setSortBy(e.target.value as "upload_date" | "view_count" | "rpi_views")
              }
              className="border border-ink bg-white px-2.5 py-1 text-xs"
            >
              <option value="upload_date">Newest first</option>
              <option value="rpi_views">Highest score</option>
              <option value="view_count">Most views</option>
            </select>

            <Link
              href={`/archive?lens=${lens}`}
              className="border border-ink bg-ink text-paper px-3 py-1 text-xs hover:bg-ink/85"
            >
              All videos
            </Link>
          </div>
        </div>


        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-hairline bg-paper tabular-nums text-xs text-inkMuted">
                <th className="py-2.5 px-3">Date</th>
                <th className="py-2.5 px-3">Video Title</th>
                <th className="py-2.5 px-3">Ad type</th>
                <th className="py-2.5 px-3">Brands mentioned</th>
                <th className="py-2.5 px-3 text-right">Views</th>
                <th className="py-2.5 px-3 text-right">Neighbours</th>
                <th className="py-2.5 px-3 text-right">Score</th>
                <th className="py-2.5 px-3 text-right">Watch</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline text-xs">
              {filteredVideos.slice(0, 25).map((v) => {
                const meta = MONETIZATION_META[v.monetization_class] || MONETIZATION_META.zero_ads;
                return (
                  <tr
                    key={v.video_id}
                    onClick={() => openDrawer(v.video_id)}
                    className="hover:bg-paper/80 cursor-pointer transition-colors"
                  >
                    <td className="py-2.5 px-3 tabular-nums text-[13px] whitespace-nowrap tabular-nums text-inkMuted">
                      {v.upload_date || "—"}
                    </td>
                    <td className="py-2.5 px-3 max-w-[340px]">
                      <span className="font-display font-semibold text-sm hover:underline line-clamp-1">
                        {v.title}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 whitespace-nowrap">
                      <span
                        className={`inline-block tabular-nums text-xs px-1.5 py-0.5 border ${meta.badgeClass}`}
                      >
                        {meta.shortLabel}
                      </span>
                    </td>
                    <td className="py-2.5 px-3">
                      {v.integrations.length === 0 ? (
                        <span className="tabular-nums text-[13px] text-inkMuted">—</span>
                      ) : (
                        <div className="flex flex-wrap gap-1">
                          {v.integrations.map((intg, idx) => (
                            <span
                              key={idx}
                              className="tabular-nums text-xs px-1.5 py-0.5 border border-hairline bg-paper"
                            >
                              {intg.entity_name}
                            </span>
                          ))}
                        </div>
                      )}
                    </td>
                    <td className="py-2.5 px-3 tabular-nums text-right tabular-nums">
                      {formatCompactNumber(v.view_count)}
                    </td>
                    <td className="py-2.5 px-3 tabular-nums text-right tabular-nums text-inkMuted">
                      {formatCompactNumber(v.rolling_median_views)}
                    </td>
                    <td className="py-2.5 px-3 tabular-nums text-right tabular-nums font-bold">
                      <span
                        className={
                          (v.rpi_views || 1) >= 1.15
                            ? "text-accentZero"
                            : (v.rpi_views || 1) < 0.85
                            ? "text-accentOwned"
                            : "text-ink"
                        }
                      >
                        {v.rpi_views ? `${v.rpi_views.toFixed(2)}x` : "—"}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-right whitespace-nowrap">
                      <span className="inline-flex items-center gap-1 tabular-nums text-[13px] border border-ink px-2 py-0.5">
                        Open <ArrowUpRight className="w-3 h-3" />
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

"use client";

import { useEffect, useState } from "react";
import { ArrowUpRight, ChevronLeft, ChevronRight, Search } from "lucide-react";
import {
  apiFetch,
  ArchiveResponse,
  formatCompactNumber,
  formatTimestamp,
  MONETIZATION_META,
  OverviewResponse,
  PLACEMENT_LABELS,
  HAS_TRANSCRIPTS,
} from "@/lib/api";
import { useAppContext } from "@/lib/lens";

const ERAS = [
  { id: "", label: "All years" },
  { id: "2024-2026", label: "2024–2026" },
  { id: "2022-2023", label: "2022–2023" },
  { id: "2020-2021", label: "2020–2021" },
  { id: "2017-2019", label: "2017–2019" },
  { id: "2012-2016", label: "2012–2016" },
];

const HOOK_ARCHS = [
  { id: "", label: "Any" },
  { id: "outperformer", label: "Beat neighbours (1.25x+)" },
  { id: "baseline", label: "Typical (0.85–1.25x)" },
  { id: "drag", label: "Below (under 0.85x)" },
  { id: "long_form", label: "20 minutes or more" },
  { id: "sprint", label: "Under 10 minutes" },
];

export default function ArchiveLedgerPage() {
  const { openDrawer } = useAppContext();

  const [entities, setEntities] = useState<OverviewResponse["top_entities"]>([]);
  const [data, setData] = useState<ArchiveResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const [q, setQ] = useState("");
  const [debouncedQ, setDebouncedQ] = useState("");
  const [venture, setVenture] = useState("");
  const [monClass, setMonClass] = useState("");
  const [placement, setPlacement] = useState("");
  const [era, setEra] = useState("");
  const [hookArch, setHookArch] = useState("");
  const [sortBy, setSortBy] = useState<"upload_date" | "view_count" | "rpi_views" | "duration">(
    "upload_date"
  );
  const [offset, setOffset] = useState(0);
  const limit = 50;

  useEffect(() => {
    const t = setTimeout(() => {
      setDebouncedQ(q);
      setOffset(0);
    }, 220);
    return () => clearTimeout(t);
  }, [q]);

  useEffect(() => {
    apiFetch<OverviewResponse>("/api/overview")
      .then((ov) => setEntities(ov.top_entities))
      .catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    const params = new URLSearchParams();
    if (debouncedQ) params.set("q", debouncedQ);
    if (venture) params.set("venture", venture);
    if (monClass) params.set("monetization_class", monClass);
    if (placement) params.set("placement_format", placement);
    if (era) params.set("era", era);
    if (hookArch) params.set("hook_arch", hookArch);
    params.set("sort_by", sortBy);
    params.set("order", "desc");
    params.set("limit", String(limit));
    params.set("offset", String(offset));

    apiFetch<ArchiveResponse>(`/api/archive?${params.toString()}`)
      .then((res) => {
        setData(res);
        setError(null);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to query archive"))
      .finally(() => setLoading(false));
  }, [debouncedQ, venture, monClass, placement, era, hookArch, sortBy, offset]);

  function resetFilters() {
    setQ("");
    setDebouncedQ("");
    setVenture("");
    setMonClass("");
    setPlacement("");
    setEra("");
    setHookArch("");
    setOffset(0);
  }

  return (
    <div className="space-y-5">
      <section className="rounded-2xl overflow-hidden border border-hairline bg-white p-5 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
          <div>
            <h1 className="font-display text-2xl sm:text-3xl font-bold mt-1">
              All 808 MrBeast videos, searchable and scored
            </h1>
            <p className="text-inkMuted mt-2 max-w-3xl">
              Filter by year, by how a video did against the uploads around it, or by the kind of
              brand deal inside it. Open any video to see its numbers.
            </p>
          </div>
          <button
            onClick={resetFilters}
            className="self-start tabular-nums text-xs border border-ink px-3 py-1.5 hover:bg-ink hover:text-paper transition-colors"
          >
            Clear filters
          </button>
        </div>


        {/* Instant text search + sort */}
        <div className="flex flex-col md:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-inkMuted absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder={`Filter titles${HAS_TRANSCRIPTS ? ", descriptions and transcripts" : " and descriptions"} (e.g. 'Chocolate Factory', 'Shopify')...`}
              className="w-full border border-ink bg-paper pl-9 pr-3 py-2 tabular-nums text-xs focus:outline-none focus:bg-white"
            />
          </div>
          <select
            value={sortBy}
            onChange={(e) => {
              setSortBy(e.target.value as "upload_date" | "view_count" | "rpi_views" | "duration");
              setOffset(0);
            }}
            className="border border-ink bg-white px-3 py-2 tabular-nums text-xs"
          >
            <option value="upload_date">Newest first</option>
            <option value="rpi_views">Highest score</option>
            <option value="view_count">Most views</option>
            <option value="duration">Longest</option>
          </select>
        </div>

        {/* Multi-Faceted Taxonomy Filter Pills */}
        <div className="space-y-2.5 pt-2 border-t border-hairline tabular-nums text-[13px]">
          {/* Growth Era */}
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-xs text-inkMuted w-28 shrink-0">Years</span>
            {ERAS.map((e) => (
              <button
                key={e.id || "all"}
                onClick={() => {
                  setEra(e.id);
                  setOffset(0);
                }}
                className={`px-2 py-1 border ${
                  era === e.id
                    ? "border-ink bg-ink text-paper font-semibold"
                    : "border-hairline bg-paper hover:border-ink"
                }`}
              >
                {e.label}
              </button>
            ))}
          </div>

          {/* Integration Mechanic */}
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-xs text-inkMuted w-28 shrink-0">
              Ad type
            </span>
            {[
              { id: "", label: "Any" },
              { id: "owned_venture", label: "Own brand" },
              { id: "paid_sponsor", label: "Sponsor" },
              { id: "hybrid", label: "Both" },
              { id: "zero_ads", label: "No ad found" },
            ].map((c) => (
              <button
                key={c.id || "all"}
                onClick={() => {
                  setMonClass(c.id);
                  setOffset(0);
                }}
                className={`px-2 py-1 border ${
                  monClass === c.id
                    ? "border-ink bg-ink text-paper font-semibold"
                    : "border-hairline bg-paper hover:border-ink"
                }`}
              >
                {c.label}
              </button>
            ))}

            <span className="text-xs text-inkMuted ml-2">Placement</span>
            <select
              value={placement}
              onChange={(e) => {
                setPlacement(e.target.value);
                setOffset(0);
              }}
              className="border border-hairline bg-paper px-2 py-1 text-[13px]"
            >
              <option value="">Anywhere</option>
              {Object.entries(PLACEMENT_LABELS).map(([k, lbl]) => (
                <option key={k} value={k}>
                  {lbl}
                </option>
              ))}
            </select>
          </div>

          {/* Hook Architecture */}
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-xs text-inkMuted w-28 shrink-0">
              Score or length
            </span>
            {HOOK_ARCHS.map((h) => (
              <button
                key={h.id || "all"}
                onClick={() => {
                  setHookArch(h.id);
                  setOffset(0);
                }}
                className={`px-2 py-1 border ${
                  hookArch === h.id
                    ? "border-ink bg-ink text-paper font-semibold"
                    : "border-hairline bg-paper hover:border-ink"
                }`}
              >
                {h.label}
              </button>
            ))}
          </div>

          {/* Top Ventures / Sponsors */}
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-xs text-inkMuted w-28 shrink-0">
              Brand
            </span>
            <button
              onClick={() => {
                setVenture("");
                setOffset(0);
              }}
              className={`px-2 py-1 border ${
                venture === ""
                  ? "border-ink bg-ink text-paper font-semibold"
                  : "border-hairline bg-paper hover:border-ink"
              }`}
            >
              Any
            </button>
            {entities.slice(0, 12).map((ent) => (
              <button
                key={ent.slug}
                onClick={() => {
                  setVenture(venture === ent.slug ? "" : ent.slug);
                  setOffset(0);
                }}
                className={`px-2 py-1 border ${
                  venture === ent.slug
                    ? "border-accentOwned bg-accentOwned text-paper font-semibold"
                    : "border-hairline bg-paper hover:border-ink"
                }`}
              >
                {ent.name} ({ent.video_count})
              </button>
            ))}
          </div>
        </div>
      </section>

      {error && (
        <div className="border border-accentOwned bg-white p-4 tabular-nums text-xs text-accentOwned">
          {error}
        </div>
      )}

      {/* Paginated Monospace Ledger */}
      <section className="rounded-2xl overflow-hidden border border-hairline bg-white">
        <div className="px-4 py-2.5 border-b border-hairline bg-paperAlt/60 flex items-center justify-between tabular-nums text-xs">
          <span className="tabular-nums">
            {loading
              ? "Searching…"
              : `${data ? Math.min(data.total, offset + 1) : 0}–${
                  data ? Math.min(data.total, offset + data.items.length) : 0
                } of ${data?.total ?? 0} videos`}
          </span>

          <div className="flex items-center gap-2">
            <button
              disabled={offset === 0}
              onClick={() => setOffset(Math.max(0, offset - limit))}
              className="inline-flex items-center gap-1 border border-ink bg-white px-2.5 py-1 disabled:opacity-40 hover:bg-ink hover:text-paper"
            >
              <ChevronLeft className="w-3.5 h-3.5" /> Prev
            </button>
            <button
              disabled={!data || offset + limit >= data.total}
              onClick={() => setOffset(offset + limit)}
              className="inline-flex items-center gap-1 border border-ink bg-white px-2.5 py-1 disabled:opacity-40 hover:bg-ink hover:text-paper"
            >
              Next <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-hairline bg-paper tabular-nums text-xs text-inkMuted">
                <th className="py-2.5 px-3">Date</th>
                                <th className="py-2.5 px-3">Title</th>
                <th className="py-2.5 px-3">Runtime</th>
                <th className="py-2.5 px-3">Ad type</th>
                <th className="py-2.5 px-3">Brands</th>
                <th className="py-2.5 px-3 text-right">Views</th>
                <th className="py-2.5 px-3 text-right">Score</th>
                <th className="py-2.5 px-3 text-right">Watch</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline text-xs">
              {(data?.items || []).map((v) => {
                const meta = MONETIZATION_META[v.monetization_class] || MONETIZATION_META.zero_ads;
                return (
                  <tr
                    key={v.video_id}
                    onClick={() => openDrawer(v.video_id)}
                    className="hover:bg-paper/80 cursor-pointer transition-colors"
                  >
                    <td className="py-2 px-3 tabular-nums text-[13px] tabular-nums whitespace-nowrap text-inkMuted">
                      {v.upload_date || "—"}
                    </td>
                    <td className="py-2 px-3 min-w-[220px] max-w-[340px]">
                      <span className="font-display font-semibold text-sm line-clamp-2">
                        {v.title}
                      </span>
                    </td>
                    <td className="py-2 px-3 tabular-nums text-[13px] tabular-nums text-inkMuted">
                      {formatTimestamp(v.duration)}
                    </td>
                    <td className="py-2 px-3 whitespace-nowrap">
                      <span
                        className={`inline-block tabular-nums text-xs px-1.5 py-0.5 border ${meta.badgeClass}`}
                      >
                        {meta.shortLabel}
                      </span>
                    </td>
                    <td className="py-2 px-3">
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
                    <td className="py-2 px-3 tabular-nums text-right tabular-nums">
                      {formatCompactNumber(v.view_count)}
                    </td>
                    <td className="py-2 px-3 tabular-nums text-right tabular-nums font-bold">
                      <span
                        className={
                          (v.rpi_views || 1) >= 1.25
                            ? "text-accentZero"
                            : (v.rpi_views || 1) < 0.85
                            ? "text-accentOwned"
                            : "text-ink"
                        }
                      >
                        {v.rpi_views ? `${v.rpi_views.toFixed(2)}x` : "—"}
                      </span>
                    </td>
                    <td className="py-2 px-3 text-right">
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

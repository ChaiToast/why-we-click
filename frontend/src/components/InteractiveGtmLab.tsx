"use client";

import { useEffect, useMemo, useState } from "react";
import { ArrowUpRight, Calculator, Clock, History } from "lucide-react";
import {
  formatCompactNumber,
  formatTimestamp,
  LabTelemetry,
  PLACEMENT_LABELS,
  HAS_TRANSCRIPTS,
} from "@/lib/api";
import { PERSONA_META, useAppContext } from "@/lib/lens";

interface Props {
  lab: LabTelemetry;
}

type LabTab = "cac" | "hooks" | "flywheel";

export function InteractiveGtmLab({ lab }: Props) {
  const { lens, openDrawer } = useAppContext();
  const [activeTab, setActiveTab] = useState<LabTab>(PERSONA_META[lens].defaultLabTab);

  // Sync default lab tab when user switches Persona Lens
  useEffect(() => {
    setActiveTab(PERSONA_META[lens].defaultLabTab);
  }, [lens]);

  // Mode 01: Attention-to-CAC Unit Economics Simulator state
  const [aov, setAov] = useState<number>(28); // Feastables multipack / CPG basket
  const [marginPct, setMarginPct] = useState<number>(62);
  const [prodSpend, setProdSpend] = useState<number>(3500000);
  const [views, setViews] = useState<number>(205_000_000);
  const [ctrCvrPct, setCtrCvrPct] = useState<number>(0.1);

  const sim = useMemo(() => {
    const costPerThousand = (prodSpend / views) * 1000;
    const grossProfitPerOrder = aov * (marginPct / 100);
    const customers = Math.round(views * (ctrCvrPct / 100));
    const grossProfit = customers * grossProfitPerOrder;
    return {
      costPerThousand,
      customers,
      revenue: customers * aov,
      grossProfit,
      costPerBuyer: customers > 0 ? prodSpend / customers : 0,
      breakEvenCvrPct: (prodSpend / grossProfitPerOrder / views) * 100,
      netReturn: grossProfit - prodSpend,
    };
  }, [aov, marginPct, prodSpend, views, ctrCvrPct]);

  // Mode 02: Hook & Placement Window Lab state
  const [selectedWindow, setSelectedWindow] = useState<string>("mid_roll_native");
  const currentWindow = useMemo(
    () =>
      lab.placement_windows.find((w) => w.placement_format === selectedWindow) ||
      lab.placement_windows[0],
    [lab.placement_windows, selectedWindow]
  );

  // Mode 03: Chronological Flywheel Scrubber (2012-2026) state
  const [eraIdx, setEraIdx] = useState<number>(Math.max(0, lab.eras.length - 1));
  const currentEra = lab.eras[eraIdx] || lab.eras[0];

  return (
    <section className="rounded-2xl overflow-hidden border border-hairline bg-white">
      {/* Lab Header + Mode Switcher */}
      <div className="border-b border-hairline bg-paperAlt/70 px-4 py-3 flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div>
          <div className="tabular-nums text-xs text-accentOwned font-semibold">
            {PERSONA_META[lens].label} view
          </div>
          <h2 className="font-display text-xl font-bold mt-0.5">
            Try the numbers yourself
          </h2>
        </div>

        <div className="inline-flex flex-wrap border border-ink bg-white tabular-nums text-xs">
          <button
            onClick={() => setActiveTab("cac")}
            className={`px-3 py-2 flex items-center gap-1.5 border-r border-hairline transition-colors ${
              activeTab === "cac" ? "bg-ink text-paper font-semibold" : "hover:bg-paperAlt"
            }`}
          >
            <Calculator className="w-3.5 h-3.5" />
            <span>Break-even simulator</span>
          </button>
          <button
            onClick={() => setActiveTab("hooks")}
            className={`px-3 py-2 flex items-center gap-1.5 border-r border-hairline transition-colors ${
              activeTab === "hooks" ? "bg-ink text-paper font-semibold" : "hover:bg-paperAlt"
            }`}
          >
            <Clock className="w-3.5 h-3.5" />
            <span>Where ads sit</span>
          </button>
          <button
            onClick={() => setActiveTab("flywheel")}
            className={`px-3 py-2 flex items-center gap-1.5 transition-colors ${
              activeTab === "flywheel" ? "bg-ink text-paper font-semibold" : "hover:bg-paperAlt"
            }`}
          >
            <History className="w-3.5 h-3.5" />
            <span>Era by era</span>
          </button>
        </div>
      </div>

      {/* Mode 01: Attention-to-CAC Simulator */}
      {activeTab === "cac" && (
        <div className="p-5 grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5 space-y-4 rounded-xl bg-paper p-4">
            <p className="font-semibold">Your assumptions. Move them and watch what has to be true.</p>
            {[
              { label: "Order value", value: aov, set: setAov, min: 5, max: 200, step: 1, show: `$${aov}` },
              { label: "Gross margin", value: marginPct, set: setMarginPct, min: 20, max: 90, step: 1, show: `${marginPct}%` },
              { label: "Production cost", value: prodSpend, set: setProdSpend, min: 100000, max: 6000000, step: 100000, show: `$${formatCompactNumber(prodSpend)}` },
              { label: "Views", value: views, set: setViews, min: 1000000, max: 400000000, step: 1000000, show: formatCompactNumber(views) },
              { label: "Viewers who buy", value: ctrCvrPct, set: setCtrCvrPct, min: 0.01, max: 1, step: 0.01, show: `${ctrCvrPct.toFixed(2)}%` },
            ].map((f) => (
              <label key={f.label} className="block space-y-1">
                <span className="flex justify-between">
                  <span>{f.label}</span>
                  <span className="font-bold tabular-nums">{f.show}</span>
                </span>
                <input
                  type="range"
                  min={f.min}
                  max={f.max}
                  step={f.step}
                  value={f.value}
                  onChange={(e) => f.set(Number(e.target.value))}
                  className="w-full"
                />
              </label>
            ))}
          </div>

          <div className="lg:col-span-7 space-y-4">
            <div className="rounded-xl bg-stage text-white p-5">
              <p>To pay for production out of first orders, you need</p>
              <p className="font-display text-5xl font-extrabold tabular-nums my-1">
                {sim.breakEvenCvrPct.toFixed(3)}%
              </p>
              <p>of viewers to buy. You assumed {ctrCvrPct.toFixed(2)}%.</p>
              <p
                className={`mt-3 font-display text-2xl font-bold ${
                  sim.netReturn >= 0 ? "text-gold" : "text-white"
                }`}
              >
                {sim.netReturn >= 0 ? "Ahead by $" : "Short by $"}
                {formatCompactNumber(Math.abs(sim.netReturn))}
              </p>
            </div>
            <dl className="grid grid-cols-2 sm:grid-cols-4 gap-4 tabular-nums">
              {[
                ["Cost per 1,000 views", `$${sim.costPerThousand.toFixed(2)}`],
                ["Buyers", formatCompactNumber(sim.customers)],
                ["Cost per buyer", `$${sim.costPerBuyer.toFixed(2)}`],
                ["Revenue", `$${formatCompactNumber(sim.revenue)}`],
              ].map(([k, v]) => (
                <div key={k} className="border-t-2 border-ink pt-2">
                  <dt className="text-sm text-inkMuted">{k}</dt>
                  <dd className="text-2xl font-bold">{v}</dd>
                </div>
              ))}
            </dl>
            <p className="text-sm text-inkMuted">
              This is arithmetic on your inputs. The archive holds no sales or conversion data. It
              leaves out ad revenue, repeat purchases, returns and other costs.
            </p>
          </div>
        </div>
      )}

      {/* Mode 02: Hook & Placement Window Lab */}
      {activeTab === "hooks" && currentWindow && (
        <div className="p-5 space-y-5">
          <p className="max-w-prose">
            Scores compare each video with its neighbours. Placement was not randomly assigned, and
            some groups are tiny, so do not read these as causes.{" "}
            <a href="/field-guide#confounding" className="text-stage font-semibold underline">
              Why that matters
            </a>
          </p>
          {/* Interactive Normalized 0-100% Runtime Strip */}
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
            {lab.placement_windows.map((w) => {
              const active = w.placement_format === selectedWindow;
              return (
                <button
                  key={w.placement_format}
                  onClick={() => setSelectedWindow(w.placement_format)}
                  className={`text-left border p-3 transition-colors ${
                    active
                      ? "border-ink bg-ink text-paper"
                      : "border-hairline bg-paper hover:border-ink"
                  }`}
                >
                  <div className="tabular-nums text-xs opacity-75">
                    {w.count} placements ({w.owned_count} own, {w.sponsor_count} sponsor)
                  </div>
                  <div className="font-display font-bold text-sm mt-1">
                    {PLACEMENT_LABELS[w.placement_format] || w.placement_format}
                  </div>
                  <div className="tabular-nums text-lg font-bold tabular-nums mt-1">
                    {w.median_rpi ? `${w.median_rpi.toFixed(3)}x` : "—"}
                    <span className="text-sm font-normal ml-1 opacity-75">median</span>
                  </div>
                  <div className="tabular-nums text-xs opacity-75 tabular-nums">
                    {w.median_start_sec !== null
                      ? `Usually at ${formatTimestamp(w.median_start_sec)} (${w.median_pct_runtime}%)`
                      : "Top-fold description link"}
                  </div>
                </button>
              );
            })}
          </div>

          {/* Verbatim Hooks from 808-Video Corpus */}
          <div className="border border-ink">
            <div className="px-4 py-2.5 border-b border-hairline bg-paperAlt/60 flex items-center justify-between tabular-nums text-[13px] ">
              <span>
                {HAS_TRANSCRIPTS ? "What was said" : "Examples"}:{" "}
                {PLACEMENT_LABELS[currentWindow.placement_format] || currentWindow.placement_format}
              </span>
              <span className="text-inkMuted">Select one to watch it</span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-px bg-hairline">
              {currentWindow.examples.map((ex, i) => (
                <button
                  key={`${ex.video_id}-${i}`}
                  onClick={() => openDrawer(ex.video_id, Math.floor(ex.start_sec || 0))}
                  className="text-left bg-white p-4 hover:bg-paper transition-colors flex flex-col justify-between gap-2"
                >
                  <div>
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <span
                        className={`tabular-nums text-xs px-1.5 py-0.5 border ${
                          ex.ownership_type === "owned"
                            ? "border-accentOwned text-accentOwned bg-accentOwned/5"
                            : "border-accentSponsor text-accentSponsor bg-accentSponsor/5"
                        }`}
                      >
                        {ex.entity_name}
                      </span>
                      <span className="tabular-nums text-[13px] tabular-nums font-bold">
                        {ex.rpi_views ? `${ex.rpi_views.toFixed(2)}x score` : "—"} ·{" "}
                        {formatCompactNumber(ex.view_count)} views
                      </span>
                    </div>
                    <div className="font-display font-bold text-sm">{ex.title}</div>
                    {ex.evidence_text && (
                      <p className="tabular-nums text-[13px] text-inkMuted mt-1.5 leading-relaxed line-clamp-3">
                        {ex.evidence_text}
                      </p>
                    )}
                  </div>
                  <div className="flex items-center justify-between tabular-nums text-xs text-ink pt-2 border-t border-hairline tabular-nums">
                    <span>
                      {ex.upload_date} · at {formatTimestamp(ex.start_sec)} (
                      {ex.pct_runtime !== null ? `${ex.pct_runtime}%` : "description"})
                    </span>
                    <ArrowUpRight className="w-3.5 h-3.5" />
                  </div>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Mode 03: Chronological Flywheel Scrubber (2012-2026) */}
      {activeTab === "flywheel" && currentEra && (
        <div className="p-5 space-y-5">
          {/* Era Scrubber Buttons */}
          <div className="grid grid-cols-1 sm:grid-cols-5 gap-2">
            {lab.eras.map((era, idx) => {
              const active = idx === eraIdx;
              return (
                <button
                  key={era.key}
                  onClick={() => setEraIdx(idx)}
                  className={`text-left border p-3 transition-colors ${
                    active
                      ? "border-ink bg-ink text-paper"
                      : "border-hairline bg-paper hover:border-ink"
                  }`}
                >
                  <div className="tabular-nums text-xs opacity-75">
                    {era.video_count} videos
                  </div>
                  <div className="font-display font-bold text-sm mt-1">{era.label}</div>
                  <div className="tabular-nums text-xs tabular-nums mt-1">
                    Median: {formatCompactNumber(era.median_views)}
                  </div>
                  <div className="tabular-nums text-xs tabular-nums opacity-80">
                    Own brand: {era.owned_plus_hybrid_pct}%
                  </div>
                </button>
              );
            })}
          </div>

          {/* Selected Era Detail Split */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-5 border border-ink bg-paper p-4 space-y-4">
              <div className="flex items-center justify-between border-b border-hairline pb-2">
                <h3 className="font-display text-lg font-bold">{currentEra.label}</h3>
                <span className="tabular-nums text-xs tabular-nums text-inkMuted">
                  {currentEra.video_count} uploads
                </span>
              </div>

              <div className="grid grid-cols-2 gap-px bg-hairline border border-ink tabular-nums">
                <div className="bg-white p-2.5">
                  <div className="text-xs text-inkMuted ">Median views</div>
                  <div className="text-lg font-bold tabular-nums">
                    {formatCompactNumber(currentEra.median_views)}
                  </div>
                </div>
                <div className="bg-white p-2.5">
                  <div className="text-xs text-inkMuted ">With own brand</div>
                  <div className="text-lg font-bold tabular-nums text-accentOwned">
                    {currentEra.owned_plus_hybrid_pct}%
                  </div>
                </div>
                <div className="bg-white p-2.5">
                  <div className="text-xs text-inkMuted ">Average length</div>
                  <div className="text-lg font-bold tabular-nums">
                    {formatTimestamp(currentEra.avg_duration_sec)}
                  </div>
                </div>
                <div className="bg-white p-2.5">
                  <div className="text-xs text-inkMuted ">Total views</div>
                  <div className="text-lg font-bold tabular-nums">
                    {formatCompactNumber(currentEra.total_views)}
                  </div>
                </div>
              </div>

              {/* Venture Milestones in Era */}
              <div>
                <div className="tabular-nums text-xs font-semibold mb-2">
                  Business milestones
                </div>
                {currentEra.milestones.length === 0 ? (
                  <p className="tabular-nums text-xs text-inkMuted border border-hairline bg-white p-3">
                    No business milestones recorded for these years.
                  </p>
                ) : (
                  <div className="space-y-1.5">
                    {currentEra.milestones.map((m, idx) => (
                      <div key={idx} className="border border-hairline bg-white p-2.5 text-xs">
                        <div className="flex justify-between tabular-nums text-xs text-inkMuted">
                          <span className=" font-semibold text-ink">{m.entity.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())}</span>
                          <span>{m.date}</span>
                        </div>
                        <div className="tabular-nums text-[13px] mt-1">{m.summary}</div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div className="lg:col-span-7 rounded-2xl overflow-hidden border border-hairline bg-white">
              <div className="px-4 py-2.5 border-b border-hairline bg-paperAlt/60 tabular-nums text-[13px] font-semibold">
                Most viewed in this era
              </div>
              <div className="divide-y divide-hairline">
                {currentEra.top_videos.map((v) => (
                  <button
                    key={v.video_id}
                    onClick={() => openDrawer(v.video_id)}
                    className="w-full text-left p-3.5 hover:bg-paper transition-colors flex items-center justify-between gap-4"
                  >
                    <div className="min-w-0">
                      <div className="tabular-nums text-xs text-inkMuted tabular-nums">
                        {v.upload_date}
                      </div>
                      <div className="font-display font-bold text-sm truncate mt-0.5">{v.title}</div>
                    </div>
                    <div className="text-right tabular-nums shrink-0 tabular-nums">
                      <div className="text-sm font-bold">{formatCompactNumber(v.view_count)}</div>
                      <div className="text-[13px] text-inkMuted">
                        Score: {v.rpi_views ? `${v.rpi_views.toFixed(2)}x` : "—"}
                      </div>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}

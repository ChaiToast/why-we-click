"use client";

import { useEffect, useState } from "react";
import { ArrowUpRight, BookOpen, Download, FileCheck2 } from "lucide-react";
import { apiFetch, assetUrl, formatTimestamp, PDF_KITS, PlaybookRecord } from "@/lib/api";
import { useAppContext } from "@/lib/lens";

export default function PlaybooksPage() {
  const { openDrawer } = useAppContext();
  const [playbooks, setPlaybooks] = useState<PlaybookRecord[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<PlaybookRecord[]>("/api/playbooks")
      .then(setPlaybooks)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load playbooks"));
  }, []);

  if (error) {
    return (
      <div className="border border-accentOwned bg-white p-6 tabular-nums text-xs text-accentOwned">
        {error}
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Downloadable Operator PDF Kits */}
      <section className="rounded-2xl overflow-hidden border border-hairline bg-white p-5 sm:p-6 space-y-5">
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4 border-b border-hairline pb-4">
          <div>
            <h1 className="font-display text-2xl sm:text-3xl font-bold mt-1">
              Free PDF briefs for marketers and founders
            </h1>
            <p className="text-inkMuted mt-2 max-w-3xl">
              Seven short briefs built from the data, each with a worksheet you can fill in for
              your own product or channel. Where the data cannot support a conclusion, they say so.
            </p>
          </div>
          <span className="tabular-nums text-xs border border-ink bg-paper px-3 py-1.5 shrink-0">
            7 PDFs
          </span>
        </div>


        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {PDF_KITS.map((kit) => {
            const isDiscovered = kit.tier === "DISCOVERED EMPIRICAL KIT";
            return (
              <div
                key={kit.slug}
                className="border border-ink bg-paper/50 flex flex-col justify-between p-4"
              >
                <div className="space-y-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={`tabular-nums text-xs px-1.5 py-0.5 border ${
                        isDiscovered
                          ? "border-accentOwned bg-accentOwned text-paper"
                          : "border-ink bg-ink text-paper"
                      }`}
                    >
                      {isDiscovered ? "Extra finding" : "Core brief"}
                    </span>
                    <span className="tabular-nums text-xs text-inkMuted">{kit.pages}</span>
                  </div>

                  <div className="tabular-nums text-xs text-inkMuted">
                    For: {kit.audience}
                  </div>
                  <h2 className="font-display text-lg font-bold leading-snug">{kit.title}</h2>
                  <p className="text-xs text-inkMuted leading-relaxed">{kit.subtitle}</p>

                  <div className="border border-hairline bg-white p-2.5 tabular-nums text-[13px]">
                    <div className="text-xs text-inkMuted">From the data</div>
                    <div className="mt-0.5 font-medium">{kit.empiricalHook}</div>
                  </div>

                  <div className="flex items-start gap-1.5 tabular-nums text-[13px] text-ink">
                    <FileCheck2 className="w-3.5 h-3.5 shrink-0 mt-0.5 text-accentZero" />
                    <span>{kit.worksheetTitle}</span>
                  </div>
                </div>

                <div className="mt-4 pt-3 border-t border-hairline flex items-center justify-between gap-2">
                  <a
                    href={assetUrl(`/kits/${kit.slug}.pdf`)}
                    download={`${kit.slug}.pdf`}
                    className="w-full inline-flex items-center justify-center gap-2 border border-ink bg-ink text-paper px-3 py-2 tabular-nums text-xs hover:bg-accentOwned hover:border-accentOwned transition-colors"
                  >
                    <Download className="w-3.5 h-3.5" /> Download PDF
                  </a>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Live Synthesized Playbook Patterns */}
      <section className="space-y-4">
        <div className="border-b border-hairline pb-2">
          <h2 className="font-display text-2xl font-bold mt-0.5">
            Ideas worth testing
          </h2>
        </div>


        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {playbooks.map((pb, idx) => (
            <article key={pb.slug} className="rounded-2xl overflow-hidden border border-hairline bg-white flex flex-col justify-between">
              <div className="p-5 space-y-4">
                <div className="flex items-center justify-between border-b border-hairline pb-3">
                  <span className="tabular-nums text-xs px-1.5 py-0.5 border border-ink bg-paper">
                    {pb.pattern_type}
                  </span>
                  <BookOpen className="w-4 h-4 text-inkMuted" />
                </div>

                <h3 className="font-display text-xl font-bold">{pb.title}</h3>
                <p className="text-sm text-inkMuted leading-relaxed">{pb.summary}</p>

                <div>
                  <h4 className="tabular-nums text-[13px] font-semibold mb-2">
                    How to try it
                  </h4>
                  <ul className="space-y-1.5">
                    {pb.mechanics.map((m, i) => (
                      <li key={i} className="tabular-nums text-xs flex items-start gap-2">
                        <span className="mt-2 h-1.5 w-1.5 rounded-full bg-stage shrink-0" />
                        <span>{m}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div>
                  <h4 className="tabular-nums text-[13px] font-semibold mb-2">
                    What the data says
                  </h4>
                  <div className="border border-hairline divide-y divide-hairline bg-paper/50">
                    {Object.entries(pb.unit_economics).map(([k, val]) => (
                      <div key={k} className="px-3 py-1.5 flex justify-between gap-3 text-xs">
                        <span className="tabular-nums text-xs text-inkMuted">
                          {k.replace(/_/g, " ")}
                        </span>
                        <span className="tabular-nums text-right font-medium">{val}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {pb.examples.length > 0 && (
                <div className="border-t border-hairline bg-paperAlt/50 p-4">
                  <div className="tabular-nums text-xs text-inkMuted mb-2">
                    Examples to watch
                  </div>
                  <div className="space-y-2">
                    {pb.examples.map((ex, i) => (
                      <button
                        key={`${ex.video_id}-${i}`}
                        onClick={() => openDrawer(ex.video_id, Math.floor(ex.start_sec || 0))}
                        className="w-full text-left block border border-hairline bg-white p-2.5 hover:border-ink transition-colors"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-display font-semibold text-xs line-clamp-1">
                            {ex.title}
                          </span>
                          <ArrowUpRight className="w-3.5 h-3.5 shrink-0" />
                        </div>
                        <div className="tabular-nums text-xs text-inkMuted mt-1 flex items-center gap-3 tabular-nums">
                          <span>{ex.entity}</span>
                          {ex.start_sec !== null && <span>@ {formatTimestamp(ex.start_sec)}</span>}
                          {ex.rpi_views !== null && <span>Score: {ex.rpi_views.toFixed(2)}x</span>}
                        </div>
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}

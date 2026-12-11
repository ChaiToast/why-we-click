"use client";

import { useMemo, useState } from "react";
import {
  formatCompactNumber,
  MONETIZATION_META,
  PLACEMENT_LABELS,
  VideoSummary,
  HAS_TRANSCRIPTS,
} from "@/lib/api";
import { useAppContext } from "@/lib/lens";

interface Props {
  videos: VideoSummary[];
}

export function RpiScatterChart({ videos }: Props) {
  const { openDrawer } = useAppContext();
  const [hovered, setHovered] = useState<VideoSummary | null>(null);
  const [eraPreset, setEraPreset] = useState<"all" | "modern" | "recent">("modern");
  const [clampY, setClampY] = useState<boolean>(true);

  const chartData = useMemo(() => {
    const minDate =
      eraPreset === "recent" ? "2022-01-01" : eraPreset === "modern" ? "2017-01-01" : "2012-01-01";

    const valid = videos
      .filter((v) => v.upload_date && v.upload_date >= minDate && v.rpi_views !== null)
      .sort((a, b) => (a.upload_date || "").localeCompare(b.upload_date || ""));
    if (valid.length === 0) return null;

    const times = valid.map((v) => new Date(v.upload_date!).getTime());
    const minT = Math.min(...times);
    const maxT = Math.max(...times);
    const spanT = Math.max(maxT - minT, 86400000);

    const rpis = valid.map((v) => v.rpi_views || 1);
    const rawMax = Math.ceil(Math.max(...rpis) * 10) / 10 + 0.2;
    const maxRpi = clampY ? 3.5 : Math.max(3.5, rawMax);
    const minRpi = 0;

    const width = 980;
    const height = 370;
    const pad = { top: 24, right: 28, bottom: 42, left: 54 };
    const innerW = width - pad.left - pad.right;
    const innerH = height - pad.top - pad.bottom;

    const points = valid.map((v, idx) => {
      const t = times[idx];
      const x = pad.left + ((t - minT) / spanT) * innerW;
      const actualRpi = v.rpi_views ?? 1.0;
      const clampedRpi = clampY ? Math.min(actualRpi, maxRpi) : actualRpi;
      const y = pad.top + innerH - ((clampedRpi - minRpi) / (maxRpi - minRpi)) * innerH;
      const r = v.primary_placement_format === "challenge_centerpiece" ? 7 : 4.2;
      return { video: v, x, y, r, isClipped: clampY && actualRpi > maxRpi };
    });

    const yTicks = (clampY ? [0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5] : [0, 1.0, maxRpi / 2, maxRpi])
      .map((val) => ({
        val: Math.round(val * 10) / 10,
        y: pad.top + innerH - ((val - minRpi) / (maxRpi - minRpi)) * innerH,
      }));

    const xTicks = [0, 0.25, 0.5, 0.75, 1].map((frac) => {
      const ts = minT + spanT * frac;
      const d = new Date(ts).toISOString().slice(0, 10);
      return { label: d, x: pad.left + frac * innerW };
    });

    const baselineY = pad.top + innerH - ((1.0 - minRpi) / (maxRpi - minRpi)) * innerH;

    return {
      width,
      height,
      pad,
      innerW,
      innerH,
      points,
      yTicks,
      xTicks,
      baselineY,
      maxRpi,
      count: valid.length,
    };
  }, [videos, eraPreset, clampY]);

  if (!chartData) {
    return (
      <div className="border border-hairline bg-white p-8 tabular-nums text-xs text-inkMuted text-center">
        No videos match the current filter selection.
      </div>
    );
  }

  return (
    <div className="rounded-2xl overflow-hidden border border-hairline bg-white">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between px-4 py-2.5 border-b border-hairline bg-paperAlt/60 gap-2">
        <div className="tabular-nums text-[13px] font-semibold">
          Every upload by date and score ({chartData.count} videos)
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex border border-ink bg-white tabular-nums text-xs">
            {[
              { id: "all", label: "All years" },
              { id: "modern", label: "Since 2017" },
              { id: "recent", label: "Since 2022" },
            ].map((p) => (
              <button
                key={p.id}
                onClick={() => setEraPreset(p.id as "all" | "modern" | "recent")}
                className={`px-2 py-1 border-r last:border-r-0 border-hairline ${
                  eraPreset === p.id ? "bg-ink text-paper font-semibold" : "hover:bg-paperAlt"
                }`}
              >
                {p.label}
              </button>
            ))}
          </div>
          <button
            onClick={() => setClampY(!clampY)}
            className={`px-2 py-1 border border-ink tabular-nums text-xs ${
              clampY ? "bg-white text-ink" : "bg-ink text-paper"
            }`}
          >
            {clampY ? "Capped at 3.5x" : "Full range"}
          </button>
        </div>
      </div>

      {/* Legend */}
      <div className="px-4 py-1.5 border-b border-hairline bg-paper/60 flex flex-wrap items-center gap-4 tabular-nums text-xs">
        {Object.entries(MONETIZATION_META).map(([key, meta]) => (
          <span key={key} className="flex items-center gap-1.5">
            <span
              className="inline-block w-2.5 h-2.5 rounded-full border border-ink/40"
              style={{ backgroundColor: meta.color }}
            />
            <span>{meta.label}</span>
          </span>
        ))}
        <span className="text-inkMuted">Large dot: product is the story. Triangle: above 3.5x.</span>
      </div>

      <div className="relative p-3">
        <svg
          viewBox={`0 0 ${chartData.width} ${chartData.height}`}
          className="w-full h-auto overflow-visible"
          role="img"
          aria-label="Scatter chart of MrBeast upload dates versus Relative Performance Index"
        >
          {chartData.yTicks.map((t) => (
            <g key={t.val}>
              <line
                x1={chartData.pad.left}
                x2={chartData.width - chartData.pad.right}
                y1={t.y}
                y2={t.y}
                stroke={t.val === 1.0 ? "#1A1445" : "#D8D9EC"}
                strokeWidth={t.val === 1.0 ? 1.2 : 0.75}
                strokeDasharray={t.val === 1.0 ? "4 3" : undefined}
              />
              <text
                x={chartData.pad.left - 8}
                y={t.y + 3}
                textAnchor="end"
                className="fill-[#58547D] text-xs"
                style={{ fontVariantNumeric: "tabular-nums" }}
              >
                {t.val.toFixed(1)}x
              </text>
            </g>
          ))}

          <text
            x={chartData.pad.left + 6}
            y={chartData.baselineY - 6}
            className="fill-[#1A1445] text-xs font-semibold"
            style={{ fontVariantNumeric: "tabular-nums" }}
          >
            1.0x: typical for its time
          </text>

          {chartData.xTicks.map((xt, idx) => (
            <g key={idx}>
              <line
                x1={xt.x}
                x2={xt.x}
                y1={chartData.pad.top}
                y2={chartData.height - chartData.pad.bottom}
                stroke="#E6E8F8"
                strokeWidth={0.75}
              />
              <text
                x={xt.x}
                y={chartData.height - chartData.pad.bottom + 18}
                textAnchor="middle"
                className="fill-[#58547D] text-xs"
                style={{ fontVariantNumeric: "tabular-nums" }}
              >
                {xt.label}
              </text>
            </g>
          ))}

          <rect
            x={chartData.pad.left}
            y={chartData.pad.top}
            width={chartData.innerW}
            height={chartData.innerH}
            fill="none"
            stroke="#1A1445"
            strokeWidth={1}
          />

          {chartData.points.map(({ video, x, y, r, isClipped }) => {
            const meta = MONETIZATION_META[video.monetization_class] || MONETIZATION_META.zero_ads;
            const isHovered = hovered?.video_id === video.video_id;
            return (
              <g
                key={video.video_id}
                className="cursor-pointer"
                onClick={() => openDrawer(video.video_id)}
                onMouseEnter={() => setHovered(video)}
                onMouseLeave={() => setHovered(null)}
              >
                {isClipped ? (
                  <polygon
                    points={`${x},${y - 5} ${x - 4.5},${y + 3.5} ${x + 4.5},${y + 3.5}`}
                    fill={meta.color}
                    stroke={isHovered ? "#1A1445" : "#FFFFFF"}
                    strokeWidth={1}
                  />
                ) : (
                  <circle
                    cx={x}
                    cy={y}
                    r={isHovered ? r + 3 : r}
                    fill={meta.color}
                    fillOpacity={video.monetization_class === "zero_ads" ? 0.7 : 0.95}
                    stroke={isHovered ? "#1A1445" : "#FFFFFF"}
                    strokeWidth={isHovered ? 2 : 0.9}
                  />
                )}
              </g>
            );
          })}
        </svg>

        <div className="mt-2 border-t border-hairline pt-2.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 min-h-[40px] tabular-nums text-xs">
          {hovered ? (
            <>
              <div className="flex flex-wrap items-center gap-2">
                <span className="px-1.5 py-0.5 bg-ink text-paper text-xs tabular-nums">
                  {hovered.upload_date}
                </span>
                <span className="font-display font-bold text-sm">{hovered.title}</span>
                {hovered.primary_venture_slug && (
                  <span className="px-1.5 py-0.5 border border-ink text-xs ">
                    {hovered.primary_venture_slug}
                  </span>
                )}
              </div>
              <div className="flex items-center gap-4 text-[13px] shrink-0 tabular-nums">
                <span>Views: {formatCompactNumber(hovered.view_count)}</span>
                <span className="font-bold">Score: {hovered.rpi_views?.toFixed(2)}x</span>
                <span className="text-inkMuted">
                  {hovered.primary_placement_format
                    ? PLACEMENT_LABELS[hovered.primary_placement_format] ||
                      hovered.primary_placement_format
                    : "No ad found"}
                </span>
              </div>
            </>
          ) : (
            <span className="text-inkMuted text-[13px]">
              Hover a dot to preview it. Select it to watch the video
              {HAS_TRANSCRIPTS && " and read the transcript"}.
            </span>
          )}
        </div>
      </div>
    </div>
  );
}

"use client";

import { useMemo, useState } from "react";
import type { GuidePoint } from "@/lib/api";
import { useAppContext } from "@/lib/lens";

const WIDTH = 640;
const HEIGHT = 150;
const PAD = 14;
const MIN = 0.1;
const MAX = 10;
const TICKS = [0.1, 0.25, 0.5, 1, 2, 4, 10];

const xFor = (rpi: number) => {
  const clamped = Math.min(MAX, Math.max(MIN, rpi));
  const t = (Math.log10(clamped) - Math.log10(MIN)) / (Math.log10(MAX) - Math.log10(MIN));
  return PAD + t * (WIDTH - PAD * 2);
};

/** Stable pseudo-random jitter so dots do not move between renders. */
const jitter = (id: string) => {
  let h = 0;
  for (let i = 0; i < id.length; i++) h = (h * 31 + id.charCodeAt(i)) % 997;
  return h / 997;
};

export function StripPlot({ points, group }: { points: GuidePoint[]; group: string }) {
  const { openDrawer } = useAppContext();
  const [hovered, setHovered] = useState<GuidePoint | null>(null);
  const { inside, outside } = useMemo(
    () => ({
      inside: points.filter((p) => p.groups.includes(group)),
      outside: points.filter((p) => !p.groups.includes(group)),
    }),
    [points, group]
  );
  const extremes = useMemo(() => {
    const sorted = [...inside].sort((a, b) => b.rpi - a.rpi);
    return sorted.length > 6 ? [...sorted.slice(0, 3), ...sorted.slice(-3)] : sorted;
  }, [inside]);

  return (
    <figure className="space-y-2">
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        className="w-full h-auto"
        role="img"
        aria-label={`Scores of ${inside.length} videos in this group compared with all other videos`}
        onMouseLeave={() => setHovered(null)}
      >
        {TICKS.map((t) => (
          <g key={t}>
            <line
              x1={xFor(t)}
              x2={xFor(t)}
              y1={8}
              y2={HEIGHT - 20}
              stroke={t === 1 ? "#1A1445" : "#D8D9EC"}
              strokeDasharray={t === 1 ? "4 3" : undefined}
            />
            <text x={xFor(t)} y={HEIGHT - 6} textAnchor="middle" fontSize="11" fill="#58547D">
              {t}x
            </text>
          </g>
        ))}
        {outside.map((p) => (
          <circle
            key={p.video_id}
            cx={xFor(p.rpi)}
            cy={14 + jitter(p.video_id) * 40}
            r={3}
            fill="#B9B8D3"
          />
        ))}
        {inside.map((p) => (
          <circle
            key={p.video_id}
            cx={xFor(p.rpi)}
            cy={78 + jitter(p.video_id) * 40}
            r={hovered?.video_id === p.video_id ? 7 : 4.5}
            fill="#3D2FE0"
            stroke="#FFFFFF"
            className="cursor-pointer"
            onMouseEnter={() => setHovered(p)}
            onClick={() => openDrawer(p.video_id)}
          />
        ))}
      </svg>
      <figcaption className="text-sm text-inkMuted min-h-[2.5rem]">
        {hovered ? (
          <>
            <span className="font-semibold text-ink">{hovered.title}</span> scored{" "}
            {hovered.rpi.toFixed(2)}x
          </>
        ) : (
          <>
            Top row: other videos. Bottom row: this group. The dashed line is a typical upload for
            its time. Select a dot to open the video.
          </>
        )}
      </figcaption>
      {extremes.length > 0 && (
        <details className="text-sm">
          <summary className="cursor-pointer font-semibold">Best and worst in this group</summary>
          <ul className="mt-2 space-y-1">
            {extremes.map((p) => (
              <li key={p.video_id}>
                <button onClick={() => openDrawer(p.video_id)} className="text-left hover:text-stage">
                  <span className="tabular-nums font-semibold">{p.rpi.toFixed(2)}x</span> {p.title}
                </button>
              </li>
            ))}
          </ul>
        </details>
      )}
    </figure>
  );
}

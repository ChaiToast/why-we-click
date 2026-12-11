"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { ArrowUpRight, Clock, ExternalLink, FileText, Link2, X } from "lucide-react";
import {
  apiFetch,
  formatCompactNumber,
  formatTimestamp,
  MONETIZATION_META,
  PLACEMENT_LABELS,
  VideoDetail,
  HAS_TRANSCRIPTS,
} from "@/lib/api";
import { VideoPlayer } from "@/components/VideoPlayer";
import { useAppContext } from "@/lib/lens";

export function VideoDrawer() {
  const { drawerVideoId, drawerTargetSec, closeDrawer } = useAppContext();
  const [video, setVideo] = useState<VideoDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeSec, setActiveSec] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [transcriptQuery, setTranscriptQuery] = useState("");

  useEffect(() => {
    if (!drawerVideoId) {
      setVideo(null);
      return;
    }
    setLoading(true);
    setError(null);
    setTranscriptQuery("");
    setPlaying(false);
    setActiveSec(drawerTargetSec || 0);
    apiFetch<VideoDetail>(`/api/videos/${drawerVideoId}`)
      .then((d) => setVideo(d))
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load anatomy"))
      .finally(() => setLoading(false));
  }, [drawerVideoId, drawerTargetSec]);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape" && drawerVideoId) closeDrawer();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [drawerVideoId, closeDrawer]);

  const filteredTranscript = useMemo(() => {
    if (!video) return [];
    const q = transcriptQuery.trim().toLowerCase();
    if (!q) return video.transcript;
    return video.transcript.filter((s) => s.text.toLowerCase().includes(q));
  }, [video, transcriptQuery]);

  if (!drawerVideoId) return null;

  const meta = video
    ? MONETIZATION_META[video.monetization_class] || MONETIZATION_META.zero_ads
    : null;

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-ink/50"
      onClick={(e) => e.target === e.currentTarget && closeDrawer()}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label={video?.title ?? "Video details"}
        className="slide-in w-full max-w-2xl bg-white h-full flex flex-col overflow-hidden shadow-lift"
      >
        {/* Drawer Header */}
        <div className="px-5 py-3.5 border-b border-hairline bg-paper flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 min-w-0">
            <span className="tabular-nums text-xs px-1.5 py-0.5 bg-ink text-paper shrink-0">
              Video
            </span>
            <span className="tabular-nums text-xs text-inkMuted truncate">{drawerVideoId}</span>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <Link
              href={`/teardowns/${drawerVideoId}${activeSec ? `?t=${Math.floor(activeSec)}` : ""}`}
              onClick={closeDrawer}
              className="inline-flex items-center gap-1 tabular-nums text-[13px] border border-ink bg-white px-2.5 py-1 hover:bg-ink hover:text-paper transition-colors"
            >
              Full page <ArrowUpRight className="w-3 h-3" />
            </Link>
            <button
              onClick={closeDrawer}
              className="border border-ink bg-white p-1 hover:bg-ink hover:text-paper transition-colors"
              aria-label="Close"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Drawer Body */}
        <div className="flex-1 overflow-y-auto p-5 space-y-5">
          {loading && (
            <div className="border border-hairline bg-paper p-8 text-center tabular-nums text-xs text-inkMuted">
              Loading…
            </div>
          )}
          {error && (
            <div className="border border-accentOwned bg-paper p-4 tabular-nums text-xs text-accentOwned">
              {error}
            </div>
          )}
          {video && meta && (
            <>
              <VideoPlayer
                videoId={video.video_id}
                title={video.title}
                thumbnail={video.thumbnail_url}
                startSec={activeSec}
                playing={playing}
                onPlay={() => setPlaying(true)}
              />
              <div className="space-y-2">
                <h2 className="font-display text-2xl font-bold leading-snug">{video.title}</h2>
                <div className="flex flex-wrap items-center gap-2 text-sm">
                  <span className={`px-2 py-0.5 rounded-full border ${meta.badgeClass}`}>
                    {meta.label}
                  </span>
                  <span className="text-inkMuted tabular-nums">
                    {video.upload_date} · {formatTimestamp(video.duration)}
                  </span>
                  <a
                    href={`https://www.youtube.com/watch?v=${video.video_id}&t=${Math.floor(activeSec)}s`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 underline text-inkMuted hover:text-ink"
                  >
                    Open on YouTube <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
              </div>

              {/* Metrics Strip */}
              <div className="grid grid-cols-4 gap-px bg-hairline border border-ink tabular-nums">
                <div className="bg-paper p-2.5">
                  <div className="text-xs text-inkMuted ">Views</div>
                  <div className="text-sm font-bold tabular-nums">
                    {formatCompactNumber(video.view_count)}
                  </div>
                </div>
                <div className="bg-paper p-2.5">
                  <div className="text-xs text-inkMuted ">Neighbours</div>
                  <div className="text-sm font-bold tabular-nums">
                    {formatCompactNumber(video.rolling_median_views)}
                  </div>
                </div>
                <div className="bg-paper p-2.5">
                  <div className="text-xs text-inkMuted ">Score</div>
                  <div className="text-sm font-bold tabular-nums">
                    {video.rpi_views ? `${video.rpi_views.toFixed(2)}x` : "—"}
                  </div>
                </div>
                <div className="bg-paper p-2.5">
                  <div className="text-xs text-inkMuted ">Like / View</div>
                  <div className="text-sm font-bold tabular-nums">
                    {video.like_to_view_ratio ? `${(video.like_to_view_ratio * 100).toFixed(2)}%` : "—"}
                  </div>
                </div>
              </div>

              {/* Per-Video Diagnostic Read */}

              {/* Detected Integrations */}
              <div>
                <h3 className="tabular-nums text-[13px] font-semibold mb-2 flex items-center gap-1.5">
                  <Clock className="w-3.5 h-3.5" /> Brand placements ({video.integrations.length})
                </h3>
                {video.integrations.length === 0 ? (
                  <p className="border border-hairline bg-paper p-3 tabular-nums text-xs text-inkMuted">
                    No brand placement found.
                  </p>
                ) : (
                  <div className="space-y-2">
                    {video.integrations.map((intg, idx) => (
                      <button
                        key={idx}
                        onClick={() => intg.start_sec !== null && setActiveSec(intg.start_sec)}
                        className="w-full text-left border border-ink p-3 bg-paper/60 hover:bg-paper transition-colors"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-display font-bold text-sm">{intg.entity_name}</span>
                          <span className="tabular-nums text-xs px-1.5 py-0.5 border border-ink bg-white">
                            {PLACEMENT_LABELS[intg.placement_format] || intg.placement_format}
                          </span>
                        </div>
                        <div className="tabular-nums text-[13px] text-inkMuted mt-1 flex flex-wrap gap-3 tabular-nums">
                          <span>Start: {formatTimestamp(intg.start_sec)}</span>
                          <span>Runtime %: {intg.pct_runtime !== null ? `${intg.pct_runtime}%` : "—"}</span>
                          <span>Airtime: {intg.airtime_sec}s</span>
                        </div>
                        {intg.evidence_text && (
                          <p className="tabular-nums text-[13px] text-ink mt-1.5">{intg.evidence_text}</p>
                        )}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {/* Outbound Links Audit */}
              <div>
                <h3 className="tabular-nums text-[13px] font-semibold mb-2 flex items-center gap-1.5">
                  <Link2 className="w-3.5 h-3.5" /> Links in the description ({video.outbound_links.length})
                </h3>
                <div className="border border-hairline divide-y divide-hairline max-h-48 overflow-y-auto">
                  {video.outbound_links.length === 0 ? (
                    <p className="p-3 tabular-nums text-xs text-inkMuted">No outbound links recorded.</p>
                  ) : (
                    video.outbound_links.map((lnk, idx) => (
                      <div key={idx} className="px-3 py-2 text-xs flex items-center justify-between gap-3">
                        <a
                          href={lnk.url}
                          target="_blank"
                          rel="noreferrer"
                          className="tabular-nums text-[13px] truncate underline text-inkMuted hover:text-ink"
                        >
                          {lnk.domain}{lnk.path}
                        </a>
                        <div className="flex items-center gap-1 shrink-0">
                          {lnk.inferred_entity && (
                            <span className="tabular-nums text-xs px-1.5 py-0.5 border border-accentOwned text-accentOwned">
                              {lnk.inferred_entity}
                            </span>
                          )}
                          {lnk.is_affiliate_or_utm && (
                            <span className="tabular-nums text-xs px-1.5 py-0.5 bg-ink text-paper">
                              UTM
                            </span>
                          )}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {HAS_TRANSCRIPTS && (
                <div>
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <h3 className="tabular-nums text-[13px] font-semibold flex items-center gap-1.5">
                      <FileText className="w-3.5 h-3.5" /> Transcript ({filteredTranscript.length})
                    </h3>
                    <input
                      type="text"
                      value={transcriptQuery}
                      onChange={(e) => setTranscriptQuery(e.target.value)}
                      placeholder="Filter transcript..."
                      className="border border-ink bg-white px-2 py-1 tabular-nums text-[13px] w-44"
                    />
                  </div>
                  <div className="border border-hairline divide-y divide-hairline max-h-72 overflow-y-auto">
                    {filteredTranscript.length === 0 ? (
                      <p className="p-3 tabular-nums text-xs text-inkMuted">
                        No transcript segments available.
                      </p>
                    ) : (
                      filteredTranscript.map((seg) => {
                        const isPitch = video.integrations.some(
                          (i) =>
                            i.start_sec !== null &&
                            i.end_sec !== null &&
                            seg.start_sec >= i.start_sec - 3 &&
                            seg.start_sec <= i.end_sec + 3
                        );
                        const isActive = activeSec > 0 && Math.abs(seg.start_sec - activeSec) < 8;
                        return (
                          <button
                            key={seg.segment_idx}
                            onClick={() => setActiveSec(seg.start_sec)}
                            className={`w-full text-left px-3 py-1.5 flex items-start gap-3 text-xs ${
                              isActive
                                ? "bg-accentOwned/15 border-l-4 border-l-accentOwned"
                                : isPitch
                                ? "bg-paperAlt border-l-2 border-l-ink"
                                : "hover:bg-paper"
                            }`}
                          >
                            <span className="tabular-nums text-xs tabular-nums text-inkMuted shrink-0 pt-0.5">
                              {formatTimestamp(seg.start_sec)}
                            </span>
                            <span className="leading-relaxed">{seg.text}</span>
                          </button>
                        );
                      })
                    )}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

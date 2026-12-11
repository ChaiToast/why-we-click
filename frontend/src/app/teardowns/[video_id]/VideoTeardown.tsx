"use client";

import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { ArrowLeft, ExternalLink, Clock, Link2, FileText } from "lucide-react";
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

export default function VideoTeardownPage() {
  const params = useParams<{ video_id: string }>();
  const searchParams = useSearchParams();
  const targetSec = Number(searchParams.get("t") || 0);

  const [video, setVideo] = useState<VideoDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [transcriptQuery, setTranscriptQuery] = useState("");
  const [activeSec, setActiveSec] = useState<number>(targetSec || 0);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    if (!params.video_id) return;
    apiFetch<VideoDetail>(`/api/videos/${params.video_id}`)
      .then((d) => {
        setVideo(d);
        if (targetSec > 0) setActiveSec(targetSec);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load video"));
  }, [params.video_id, targetSec]);

  const filteredTranscript = useMemo(() => {
    if (!video) return [];
    const q = transcriptQuery.trim().toLowerCase();
    if (!q) return video.transcript;
    return video.transcript.filter((seg) => seg.text.toLowerCase().includes(q));
  }, [video, transcriptQuery]);

  if (error) {
    return (
      <div className="border border-accentOwned bg-white p-6 tabular-nums text-xs text-accentOwned">
        {error}
      </div>
    );
  }

  if (!video) {
    return (
      <div className="border border-hairline bg-white p-12 text-center tabular-nums text-xs text-inkMuted">
        Loading…
      </div>
    );
  }

  const meta = MONETIZATION_META[video.monetization_class] || MONETIZATION_META.zero_ads;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <Link
          href="/data"
          className="inline-flex items-center gap-1.5 tabular-nums text-xs border border-ink bg-white px-3 py-1.5 hover:bg-ink hover:text-paper transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> Back to the data lab
        </Link>
        <a
          href={`https://www.youtube.com/watch?v=${video.video_id}&t=${Math.floor(activeSec)}s`}
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-1.5 tabular-nums text-xs border border-ink bg-ink text-paper px-3 py-1.5 hover:bg-ink/85"
        >
          Watch on YouTube @ {formatTimestamp(activeSec)} <ExternalLink className="w-3.5 h-3.5" />
        </a>
      </div>

      {/* Video Header Dossier */}
      <section className="rounded-2xl overflow-hidden border border-hairline bg-white p-5 grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-4">
          <VideoPlayer
            videoId={video.video_id}
            title={video.title}
            thumbnail={video.thumbnail_url}
            startSec={activeSec}
            playing={playing}
            onPlay={() => setPlaying(true)}
          />
          <div className="mt-3 grid grid-cols-3 gap-px bg-hairline border border-ink tabular-nums">
            <div className="bg-paper p-2">
              <div className="text-xs text-inkMuted ">Views</div>
              <div className="text-sm font-bold tabular-nums">
                {formatCompactNumber(video.view_count)}
              </div>
            </div>
            <div className="bg-paper p-2">
              <div className="text-xs text-inkMuted ">Neighbours</div>
              <div className="text-sm font-bold tabular-nums">
                {formatCompactNumber(video.rolling_median_views)}
              </div>
            </div>
            <div className="bg-paper p-2">
              <div className="text-xs text-inkMuted ">Score</div>
              <div className="text-sm font-bold tabular-nums">
                {video.rpi_views ? `${video.rpi_views.toFixed(2)}x` : "—"}
              </div>
            </div>
          </div>
        </div>

        <div className="lg:col-span-8 space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <span className={`tabular-nums text-xs px-2 py-0.5 border ${meta.badgeClass}`}>
              {meta.label}
            </span>
            <span className="tabular-nums text-xs text-inkMuted">
              {video.channel} · {video.upload_date} · Runtime {formatTimestamp(video.duration)}
            </span>
            <span className="tabular-nums text-xs text-inkMuted">
              Like/View: {video.like_to_view_ratio ? `${(video.like_to_view_ratio * 100).toFixed(2)}%` : "—"}
            </span>
          </div>

          <h1 className="font-display text-2xl sm:text-3xl font-bold leading-snug">
            {video.title}
          </h1>

          {/* Detected Placement Cards */}
          <div>
            <h2 className="tabular-nums text-[13px] font-semibold mb-2 flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5" /> Brand placements ({video.integrations.length})
            </h2>
            {video.integrations.length === 0 ? (
              <div className="border border-hairline bg-paper p-3 tabular-nums text-xs text-inkMuted">
                No brand placement found.
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {video.integrations.map((intg, idx) => (
                  <div
                    key={idx}
                    onClick={() => intg.start_sec !== null && setActiveSec(intg.start_sec)}
                    className="border border-ink p-3 bg-paper/60 hover:bg-paper cursor-pointer transition-colors"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-display font-bold text-base">{intg.entity_name}</span>
                      <span className="tabular-nums text-xs px-1.5 py-0.5 border border-ink bg-white">
                        {PLACEMENT_LABELS[intg.placement_format] || intg.placement_format}
                      </span>
                    </div>
                    <div className="tabular-nums text-[13px] text-inkMuted mt-1 flex flex-wrap gap-3">
                      <span>Timestamp: {formatTimestamp(intg.start_sec)}</span>
                      <span>
                        Runtime %: {intg.pct_runtime !== null ? `${intg.pct_runtime}%` : "—"}
                      </span>
                      <span>Airtime: {intg.airtime_sec}s</span>
                      <span>Conf: {Math.round(intg.confidence * 100)}%</span>
                    </div>
                    {intg.hook_notes && (
                      <p className="tabular-nums text-[13px] mt-1.5 text-ink">{intg.hook_notes}</p>
                    )}
                    {intg.evidence_text && (
                      <p className="tabular-nums text-xs text-inkMuted mt-1 line-clamp-2">
                        {intg.evidence_text}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Description links, and the transcript where it is published */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Outbound Links & UTM Audit */}
        <section
          className={`${HAS_TRANSCRIPTS ? "lg:col-span-5" : "lg:col-span-12"} rounded-2xl overflow-hidden border border-hairline bg-white`}
        >
          <div className="px-4 py-3 border-b border-hairline bg-paperAlt/60 tabular-nums text-xs font-semibold flex items-center gap-2">
            <Link2 className="w-3.5 h-3.5" /> Links in the description (
            {video.outbound_links.length})
          </div>
          <div className="divide-y divide-hairline max-h-[540px] overflow-y-auto">
            {video.outbound_links.length === 0 ? (
              <p className="p-4 tabular-nums text-xs text-inkMuted">
                No outbound URLs extracted from video description.
              </p>
            ) : (
              video.outbound_links.map((lnk, idx) => (
                <div key={idx} className="p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="tabular-nums font-bold">{lnk.domain}</span>
                    <div className="flex items-center gap-1">
                      {lnk.inferred_entity && (
                        <span className="tabular-nums text-xs px-1.5 py-0.5 border border-accentOwned text-accentOwned">
                          {lnk.inferred_entity}
                        </span>
                      )}
                      {lnk.is_affiliate_or_utm && (
                        <span className="tabular-nums text-xs px-1.5 py-0.5 border border-ink bg-ink text-paper">
                          Tracked link
                        </span>
                      )}
                    </div>
                  </div>
                  <a
                    href={lnk.url}
                    target="_blank"
                    rel="noreferrer"
                    className="tabular-nums text-[13px] text-inkMuted hover:text-ink underline break-all block"
                  >
                    {lnk.url}
                  </a>
                  {Object.keys(lnk.utm_params).length > 0 && (
                    <div className="tabular-nums text-xs bg-paper p-1.5 border border-hairline">
                      {Object.entries(lnk.utm_params)
                        .map(([k, v]) => `${k}=${v}`)
                        .join(" · ")}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </section>

        {HAS_TRANSCRIPTS && (
          <section className="lg:col-span-7 rounded-2xl overflow-hidden border border-hairline bg-white">
            <div className="px-4 py-2.5 border-b border-hairline bg-paperAlt/60 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div className="tabular-nums text-xs font-semibold flex items-center gap-2">
                <FileText className="w-3.5 h-3.5" /> Transcript (
                {filteredTranscript.length} segments)
              </div>
              <input
                type="text"
                value={transcriptQuery}
                onChange={(e) => setTranscriptQuery(e.target.value)}
                placeholder="Filter transcript text..."
                className="border border-ink bg-white px-2.5 py-1 tabular-nums text-xs w-full sm:w-56"
              />
            </div>

            <div className="divide-y divide-hairline max-h-[540px] overflow-y-auto">
              {filteredTranscript.length === 0 ? (
                <p className="p-4 tabular-nums text-xs text-inkMuted">
                  No transcript segments available for this filter.
                </p>
              ) : (
                filteredTranscript.map((seg) => {
                  const isIntegrationWindow = video.integrations.some(
                    (i) =>
                      i.start_sec !== null &&
                      i.end_sec !== null &&
                      seg.start_sec >= i.start_sec - 3 &&
                      seg.start_sec <= i.end_sec + 3
                  );
                  const isFocused =
                    activeSec > 0 && Math.abs(seg.start_sec - activeSec) < 8;
                  return (
                    <button
                      key={seg.segment_idx}
                      onClick={() => setActiveSec(seg.start_sec)}
                      className={`w-full text-left px-4 py-2 flex items-start gap-3 transition-colors ${
                        isFocused
                          ? "bg-accentOwned/15 border-l-4 border-l-accentOwned"
                          : isIntegrationWindow
                          ? "bg-paperAlt/70 border-l-2 border-l-ink"
                          : "hover:bg-paper"
                      }`}
                    >
                      <span className="tabular-nums text-[13px] tabular-nums text-inkMuted shrink-0 pt-0.5">
                        {formatTimestamp(seg.start_sec)}
                      </span>
                      <span className="text-xs leading-relaxed">
                        {seg.text}
                        {isIntegrationWindow && (
                          <span className="ml-2 tabular-nums text-xs px-1 py-0.5 border border-accentOwned text-accentOwned">
                            Brand mention
                          </span>
                        )}
                      </span>
                    </button>
                  );
                })
              )}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}

"use client";

import { Play } from "lucide-react";
import { formatTimestamp } from "@/lib/api";

/**
 * Shows the thumbnail until asked, then plays from the chosen moment.
 * Nothing loads from the video player before the first click.
 */
export function VideoPlayer({
  videoId,
  title,
  thumbnail,
  startSec,
  playing,
  onPlay,
}: {
  videoId: string;
  title: string;
  thumbnail: string | null;
  startSec: number;
  playing: boolean;
  onPlay: () => void;
}) {
  const start = Math.max(0, Math.floor(startSec));
  if (playing) {
    return (
      <iframe
        key={start}
        src={`https://www.youtube-nocookie.com/embed/${videoId}?start=${start}&autoplay=1&rel=0`}
        title={title}
        allow="autoplay; encrypted-media; picture-in-picture; fullscreen"
        allowFullScreen
        className="w-full aspect-video rounded-xl bg-ink"
      />
    );
  }
  return (
    <button
      onClick={onPlay}
      className="group relative block w-full aspect-video rounded-xl overflow-hidden bg-ink"
      aria-label={`Play ${title} from ${formatTimestamp(start)}`}
    >
      {thumbnail && <img src={thumbnail} alt="" className="w-full h-full object-cover" />}
      <span className="absolute bottom-3 left-3 inline-flex items-center gap-2 rounded-full bg-white text-ink font-bold px-4 py-1.5 group-hover:bg-gold">
        <Play className="w-4 h-4 fill-current" /> Play from {formatTimestamp(start)}
      </span>
    </button>
  );
}

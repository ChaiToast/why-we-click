import { readFile } from "node:fs/promises";
import path from "node:path";
import { Suspense } from "react";
import VideoTeardown from "./VideoTeardown";

/** The static build writes one page per video; the dev server renders on demand. */
export async function generateStaticParams() {
  if (process.env.NEXT_PUBLIC_STATIC !== "1") return [];
  const file = path.join(process.cwd(), "public", "data", "video-ids.json");
  const ids: string[] = JSON.parse(await readFile(file, "utf8"));
  return ids.map((video_id) => ({ video_id }));
}

export const metadata = {
  title: "Video breakdown",
  description: "One MrBeast upload: its views against the videos around it, and every brand placement found in it.",
};

export default function Page() {
  return (
    <Suspense fallback={<p className="p-12 text-center text-inkMuted">Loading the video…</p>}>
      <VideoTeardown />
    </Suspense>
  );
}

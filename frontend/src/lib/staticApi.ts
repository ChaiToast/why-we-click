/**
 * The API, answered in the browser from the JSON that scripts/build_static.py
 * writes. Filtering here mirrors backend/main.py and backend/psychology.py;
 * tests/static_parity.mjs checks that the two still agree.
 */
import type {
  ArchiveResponse,
  GameData,
  GameOption,
  OverviewResponse,
  SearchHit,
  VideoSummary,
} from "./api";

export type LoadJson = <T>(file: string) => Promise<T>;

/** video_id to description. Transcripts are not published. */
type Descriptions = Record<string, string>;

type GameFile = Omit<GameData, "rounds" | "pair_pool"> & {
  pool: GameOption[];
  pairs: Array<[number, number]>;
};

type Meta = { eras: Record<string, [string, string]> };

export async function staticFetch(path: string, load: LoadJson): Promise<unknown> {
  const url = new URL(path, "http://static.local");
  const route = url.pathname.replace(/^\/api\//, "");
  const params = url.searchParams;

  if (route === "game") return dealGame(await load<GameFile>("game.json"), params);
  if (route === "archive") return queryArchive(params, load);
  if (route === "search") return searchVideos(params, load);
  return load(`${route}.json`);
}

function shuffle<T>(items: T[]): T[] {
  for (let i = items.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [items[i], items[j]] = [items[j], items[i]];
  }
  return items;
}

function dealGame(file: GameFile, params: URLSearchParams): GameData {
  const size = Number(params.get("rounds") || 8);
  const used = new Set<number>();
  const rounds: GameData["rounds"] = [];
  for (const [winner, loser] of shuffle([...file.pairs])) {
    if (used.has(winner) || used.has(loser)) continue;
    used.add(winner).add(loser);
    rounds.push({
      options: shuffle([file.pool[winner], file.pool[loser]]),
      winner_id: file.pool[winner].video_id,
    });
    if (rounds.length === size) break;
  }
  return {
    rounds,
    pair_pool: file.pairs.length,
    win_rates: file.win_rates,
    window_days: file.window_days,
    min_ratio: file.min_ratio,
  };
}

function matchesHook(video: VideoSummary, hook: string): boolean {
  const rpi = video.rpi_views || 0;
  if (hook === "outperformer") return rpi >= 1.25;
  if (hook === "baseline") return rpi >= 0.85 && rpi < 1.25;
  if (hook === "drag") return rpi < 0.85;
  if (hook === "long_form") return video.duration >= 1200;
  if (hook === "sprint") return video.duration < 600;
  return true;
}

function matchesText(video: VideoSummary, descriptions: Descriptions, q: string): boolean {
  return (
    video.title.toLowerCase().includes(q) ||
    (descriptions[video.video_id] || "").toLowerCase().includes(q)
  );
}

async function queryArchive(params: URLSearchParams, load: LoadJson): Promise<ArchiveResponse> {
  const q = (params.get("q") || "").trim().toLowerCase();
  const venture = params.get("venture");
  const placement = params.get("placement_format");
  const monClass = params.get("monetization_class");
  const hook = params.get("hook_arch");
  const sortBy = (params.get("sort_by") || "upload_date") as
    | "upload_date"
    | "view_count"
    | "rpi_views"
    | "duration";
  const direction = params.get("order") === "asc" ? 1 : -1;
  const limit = Number(params.get("limit") || 50);
  const offset = Number(params.get("offset") || 0);

  const overview = await load<OverviewResponse>("overview.json");
  const era = params.get("era");
  const bounds = era ? (await load<Meta>("meta.json")).eras[era] : undefined;

  const descriptions = q ? await load<Descriptions>("descriptions.json") : {};

  const filtered = overview.timeline_points.filter((v) => {
    if (q && !matchesText(v, descriptions, q)) return false;
    if (venture && !v.integrations.some((i) => i.entity_slug === venture)) return false;
    if (placement && !v.integrations.some((i) => i.placement_format === placement)) return false;
    if (monClass && v.monetization_class !== monClass) return false;
    if (bounds) {
      const date = v.upload_date || "";
      if (date < bounds[0] || date > bounds[1]) return false;
    }
    return !hook || matchesHook(v, hook);
  });

  const key = (v: VideoSummary) => v[sortBy] || (sortBy === "upload_date" ? "" : 0);
  filtered.sort((a, b) => {
    const x = key(a);
    const y = key(b);
    return x === y ? 0 : (x < y ? -1 : 1) * direction;
  });

  return { total: filtered.length, limit, offset, items: filtered.slice(offset, offset + limit) };
}

/** Exact-phrase search of titles and descriptions, newest video first. */
async function searchVideos(params: URLSearchParams, load: LoadJson): Promise<SearchHit[]> {
  const q = (params.get("q") || "").trim().toLowerCase();
  const limit = Number(params.get("limit") || 20);
  if (!q) return [];

  const [overview, descriptions] = await Promise.all([
    load<OverviewResponse>("overview.json"),
    load<Descriptions>("descriptions.json"),
  ]);

  const hits: SearchHit[] = [];
  // timeline_points is oldest first.
  for (let n = overview.timeline_points.length - 1; n >= 0 && hits.length < limit; n--) {
    const video = overview.timeline_points[n];
    if (!matchesText(video, descriptions, q)) continue;
    const description = descriptions[video.video_id] || "";
    // Show the words around the match, or the opening line when only the title matched.
    const at = description.toLowerCase().indexOf(q);
    const snippet = description.slice(Math.max(0, at - 40), Math.max(0, at - 40) + 160);
    hits.push({
      video_id: video.video_id,
      title: video.title,
      upload_date: video.upload_date,
      channel: video.channel,
      start_sec: 0,
      end_sec: 0,
      snippet: snippet.replace(/\s+/g, " ").trim(),
      score: 1,
      match_type: "keyword",
      entities: [],
    });
  }
  return hits;
}

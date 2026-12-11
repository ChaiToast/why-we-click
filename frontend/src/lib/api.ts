import { staticFetch } from "./staticApi";

/** Set by scripts/build_static.py: answer from JSON files, no API server. */
const STATIC = process.env.NEXT_PUBLIC_STATIC === "1";
const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH || "";

/** The public build leaves out the creator's spoken words; the local one keeps them. */
export const HAS_TRANSCRIPTS = !STATIC;

/** URL of a file in public/, for plain links and fetches that Next does not rewrite. */
export const assetUrl = (path: string) => `${BASE_PATH}${path}`;

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

export interface OutboundLink {
  url: string;
  domain: string;
  path: string;
  utm_params: Record<string, string>;
  is_affiliate_or_utm: boolean;
  inferred_entity: string | null;
}

export interface IntegrationRecord {
  id?: number;
  video_id: string;
  entity_slug: string;
  entity_name: string;
  ownership_type: string;
  placement_format: string;
  start_sec: number | null;
  end_sec: number | null;
  pct_runtime: number | null;
  airtime_sec: number;
  confidence: number;
  detection_source: string | null;
  evidence_text: string | null;
  hook_notes: string | null;
}

export interface VideoSummary {
  video_id: string;
  channel: string;
  title: string;
  upload_date: string | null;
  duration: number;
  view_count: number;
  like_count: number;
  comment_count: number;
  thumbnail_url: string | null;
  has_transcript: boolean;
  rolling_median_views: number | null;
  like_to_view_ratio: number | null;
  rpi_views: number | null;
  rpi_engagement: number | null;
  composite_rpi: number | null;
  monetization_class: "owned_venture" | "paid_sponsor" | "hybrid" | "zero_ads" | string;
  integration_count: number;
  primary_venture_slug: string | null;
  primary_placement_format: string | null;
  integrations: IntegrationRecord[];
}

export interface TranscriptSegment {
  segment_idx: number;
  start_sec: number;
  end_sec: number;
  text: string;
}

export interface VideoDetail extends VideoSummary {
  description: string;
  tags: string[];
  chapters: Array<{ title?: string; start_time?: number; end_time?: number }>;
  outbound_links: OutboundLink[];
  transcript: TranscriptSegment[];
}

export interface OverviewResponse {
  total_videos: number;
  total_views: number;
  total_likes: number;
  videos_with_transcript: number;
  total_integrations: number;
  monetization_breakdown: Record<string, number>;
  rpi_comparison: Record<string, { count: number; avg_rpi: number | null; median_rpi: number | null }>;
  top_entities: Array<{
    slug: string;
    name: string;
    ownership_type: string;
    video_count: number;
    integration_count: number;
  }>;
  timeline_points: VideoSummary[];
}

export interface EraBucket {
  key: string;
  label: string;
  start_date: string;
  end_date: string;
  video_count: number;
  median_views: number;
  total_views: number;
  median_rpi: number;
  avg_duration_sec: number;
  owned_plus_hybrid_pct: number;
  sponsor_plus_hybrid_pct: number;
  classes: Record<string, number>;
  top_videos: Array<{
    video_id: string;
    title: string;
    upload_date: string | null;
    view_count: number;
    rpi_views: number | null;
    monetization_class: string;
  }>;
  milestones: Array<{
    date: string | null;
    entity: string;
    event_type: string;
    reported_metric: string | null;
    summary: string;
  }>;
}

export interface PlacementWindowStat {
  placement_format: string;
  count: number;
  owned_count: number;
  sponsor_count: number;
  median_rpi: number | null;
  avg_rpi: number | null;
  median_start_sec: number | null;
  median_pct_runtime: number | null;
  examples: Array<{
    video_id: string;
    title: string;
    upload_date: string | null;
    view_count: number;
    entity_name: string;
    ownership_type: string;
    start_sec: number | null;
    pct_runtime: number | null;
    rpi_views: number | null;
    evidence_text: string | null;
  }>;
}

export interface LabTelemetry {
  eras: EraBucket[];
  placement_windows: PlacementWindowStat[];
  annual_mix: Array<{
    year: number;
    total: number;
    owned_venture: number;
    paid_sponsor: number;
    hybrid: number;
    zero_ads: number;
  }>;
  link_audit: {
    total_links: number;
    utm_affiliate_links: number;
    top_domains: Array<{ domain: string; count: number }>;
  };
}

export interface ArchiveResponse {
  total: number;
  limit: number;
  offset: number;
  items: VideoSummary[];
}

export interface VentureSummary {
  slug: string;
  name: string;
  category: string;
  ownership_type: string;
  launch_date: string | null;
  status: string | null;
  summary: string | null;
  key_metrics: Record<string, string>;
  video_count: number;
  total_views_exposed: number;
  avg_rpi_views: number | null;
  median_rpi_views?: number | null;
  rpi_delta_vs_baseline?: number | null;
  avg_start_sec?: number | null;
  avg_pct_runtime?: number | null;
  milestone_count: number;
  placement_formats: Record<string, number>;
}

export interface VentureDetail extends VentureSummary {
  milestones: Array<{
    id: number;
    date: string | null;
    entity: string;
    event_type: string;
    reported_metric: string | null;
    source_url: string | null;
    summary: string;
  }>;
  integrations: Array<
    IntegrationRecord & {
      title: string;
      upload_date: string | null;
      view_count: number;
      duration: number;
      thumbnail_url: string | null;
      rpi_views: number | null;
      composite_rpi: number | null;
    }
  >;
}

export interface PlaybookRecord {
  slug: string;
  title: string;
  pattern_type: string;
  summary: string;
  mechanics: string[];
  unit_economics: Record<string, string>;
  examples: Array<{
    video_id: string;
    title: string;
    entity: string;
    start_sec: number | null;
    rpi_views: number | null;
    evidence: string | null;
  }>;
  updated_at: string;
}

export interface SearchHit {
  video_id: string;
  title: string;
  upload_date: string | null;
  channel: string;
  start_sec: number;
  end_sec: number;
  snippet: string;
  score: number;
  match_type: string;
  entities: string[];
}

export interface PdfKitSpec {
  code: string;
  slug: string;
  tier: "CORE KIT" | "DISCOVERED EMPIRICAL KIT";
  audience: string;
  title: string;
  subtitle: string;
  empiricalHook: string;
  worksheetTitle: string;
  pages: string;
}

export const PDF_KITS: PdfKitSpec[] = [
  {
    code: "KIT 01",
    slug: "loss-leader-attention-arbitrage-formula",
    tier: "CORE KIT",
    audience: "Founders and finance leads",
    title: "Spend on the show, earn on the shelf",
    subtitle: "How videos can pay for a product business, and the sum to check before you try it",
    empiricalHook: "A $3.5M video needs about 4 in every 1,000 viewers to buy at $4 profit an order",
    worksheetTitle: "What is an audience worth to your product?",
    pages: "2 pages",
  },
  {
    code: "KIT 02",
    slug: "45-second-hook-placement-blueprint",
    tier: "CORE KIT",
    audience: "Marketers and creative leads",
    title: "Where brand mentions sit in a video",
    subtitle: "What the timing data shows, and what it cannot",
    empiricalHook: "The largest group of brand mentions starts about halfway through",
    worksheetTitle: "Test placement on your own channel",
    pages: "1 page",
  },
  {
    code: "KIT 03",
    slug: "creator-to-holding-company-moat",
    tier: "CORE KIT",
    audience: "Investors and strategy teams",
    title: "From creator to holding company",
    subtitle: "How one audience was turned into a dozen businesses, and what to check before backing the next one",
    empiricalHook: "12 businesses sold to one audience; valued at about $5B while losing money",
    worksheetTitle: "Questions to ask a creator-led company",
    pages: "2 pages",
  },
  {
    code: "KIT 04",
    slug: "808-video-empirical-executive-monograph",
    tier: "CORE KIT",
    audience: "Anyone who wants the whole picture",
    title: "The full report: 808 videos, one method",
    subtitle: "How every number on Why We Click was worked out, and what it found",
    empiricalHook: "808 videos, 58.45B views, 1,269 head-to-head pairs",
    worksheetTitle: "What this research cannot tell you",
    pages: "2 pages",
  },
  {
    code: "KIT 05",
    slug: "sponsor-to-owned-brand-replacement",
    tier: "DISCOVERED EMPIRICAL KIT",
    audience: "Investors and media teams",
    title: "From sponsors to own brands",
    subtitle: "How the channel swapped other companies' ads for its own products, 2017 to 2026",
    empiricalHook: "Own brands in 0% of 2017 videos, 54% of 2024–26 videos",
    worksheetTitle: "Should your next slot sell a sponsor or your own product?",
    pages: "2 pages",
  },
  {
    code: "KIT 06",
    slug: "mid-roll-native-retention-arbitrage",
    tier: "DISCOVERED EMPIRICAL KIT",
    audience: "Marketers and brand teams",
    title: "The early-ad myth",
    subtitle: "How a confident conclusion falls apart on a small sample",
    empiricalHook: "“Early ads kill views” rested on just 7 videos",
    worksheetTitle: "Five questions before you believe a comparison",
    pages: "1 page",
  },
  {
    code: "KIT 07",
    slug: "outbound-funnel-utm-attribution-audit",
    tier: "DISCOVERED EMPIRICAL KIT",
    audience: "Growth and analytics teams",
    title: "How video descriptions send people to shops",
    subtitle: "What thousands of description links show about tracking where buyers come from",
    empiricalHook: "4,748 links in 808 descriptions; 581 carry tracking tags",
    worksheetTitle: "Checklist for your own video descriptions",
    pages: "1 page",
  },
];

const jsonCache = new Map<string, Promise<unknown>>();

function loadJson<T>(file: string): Promise<T> {
  let pending = jsonCache.get(file);
  if (!pending) {
    pending = fetch(assetUrl(`/data/${file}`)).then((res) => {
      if (!res.ok) throw new Error(`Could not load ${file} (${res.status})`);
      return res.json();
    });
    pending.catch(() => jsonCache.delete(file));
    jsonCache.set(file, pending);
  }
  return pending as Promise<T>;
}

export async function apiFetch<T>(path: string): Promise<T> {
  if (STATIC) return staticFetch(path, loadJson) as Promise<T>;
  const res = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
  if (!res.ok) {
    throw new Error(`API ${path} failed (${res.status})`);
  }
  return res.json();
}

export function formatCompactNumber(num: number | null | undefined): string {
  if (num === null || num === undefined) return "—";
  if (num >= 1_000_000_000) return `${(num / 1_000_000_000).toFixed(2)}B`;
  if (num >= 1_000_000) return `${(num / 1_000_000).toFixed(1)}M`;
  if (num >= 1_000) return `${(num / 1_000).toFixed(1)}K`;
  return String(num);
}

export function formatTimestamp(sec: number | null | undefined): string {
  if (sec === null || sec === undefined) return "—";
  const total = Math.max(0, Math.floor(sec));
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

export const MONETIZATION_META: Record<
  string,
  { label: string; shortLabel: string; color: string; badgeClass: string }
> = {
  owned_venture: {
    label: "Own brand",
    shortLabel: "Own brand",
    color: "#D6336C",
    badgeClass: "border-[#D6336C] text-[#D6336C] bg-[#D6336C]/5",
  },
  paid_sponsor: {
    label: "Sponsor",
    shortLabel: "Sponsor",
    color: "#1C7ED6",
    badgeClass: "border-[#1C7ED6] text-[#1C7ED6] bg-[#1C7ED6]/5",
  },
  hybrid: {
    label: "Both",
    shortLabel: "Both",
    color: "#B08900",
    badgeClass: "border-[#B08900] text-[#8A6B00] bg-[#B08900]/10",
  },
  zero_ads: {
    label: "No ad found",
    shortLabel: "No ad",
    color: "#A9A8C4",
    badgeClass: "border-hairline text-inkMuted bg-paper",
  },
};

export const PLACEMENT_LABELS: Record<string, string> = {
  pre_roll_hook: "Pre-Roll Hook (0:00–0:45)",
  mid_roll_native: "Mid-Roll Native",
  challenge_centerpiece: "Challenge Centerpiece",
  end_screen_cta: "End-Screen CTA",
  description_only: "Description-Only Link",
};

export interface ShareStats {
  n: number;
  hits: number;
  share: number | null;
  low: number;
  high: number;
  median_rpi: number | null;
}

export type WinRates = Record<string, { pairs: number; win_share: number | null }>;

export interface GuidePoint {
  video_id: string;
  title: string;
  rpi: number;
  groups: string[];
}

export interface FieldGuideData {
  since: string;
  beat_threshold: number;
  baseline: ShareStats;
  groups: Record<string, ShareStats>;
  sponsor: ShareStats;
  win_rates: WinRates;
  helping: { counted: ShareStats; uncounted: ShareStats; below_year_median: number };
  survivorship: { top_n: number; top_with_money: number; all_with_money: number; all_n: number };
  preroll: {
    n: number;
    median_rpi: number | null;
    cases: Array<{ video_id: string; title: string; upload_date: string; rpi: number; entity_name: string }>;
  };
  points: GuidePoint[];
}

export interface GameOption {
  video_id: string;
  title: string;
  upload_date: string;
  views: number;
  thumbnail_url: string;
  features: string[];
  money: number | null;
  duration: number;
}

export interface GameData {
  rounds: Array<{ options: GameOption[]; winner_id: string }>;
  pair_pool: number;
  win_rates: WinRates;
  window_days: number;
  min_ratio: number;
}

import type { MetadataRoute } from "next";
import { SITE_URL } from "@/lib/site";

export const dynamic = "force-static";

const PAGES: { path: string; priority: number }[] = [
  { path: "/", priority: 1 },
  { path: "/field-guide/", priority: 0.9 },
  { path: "/money/", priority: 0.9 },
  { path: "/ventures/", priority: 0.8 },
  { path: "/data/", priority: 0.7 },
  { path: "/archive/", priority: 0.6 },
  { path: "/playbooks/", priority: 0.6 },
];

export default function sitemap(): MetadataRoute.Sitemap {
  return PAGES.map((p) => ({ url: `${SITE_URL}${p.path}`, priority: p.priority, changeFrequency: "monthly" }));
}

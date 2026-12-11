import { readFile } from "node:fs/promises";
import path from "node:path";
import type { FieldGuideData } from "./api";

/**
 * Field Guide numbers at build time, so findings appear in the page's HTML.
 * The static build writes them to public/data; the local setup asks the API.
 * Returns null if neither is available, and pages then leave the numbers out.
 */
export async function fieldGuideNumbers(): Promise<FieldGuideData | null> {
  try {
    const file = path.join(process.cwd(), "public", "data", "field-guide.json");
    return JSON.parse(await readFile(file, "utf8"));
  } catch {
    /* not a static build */
  }
  try {
    const base = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
    const res = await fetch(`${base}/api/field-guide`, { cache: "force-cache" });
    return res.ok ? await res.json() : null;
  } catch {
    return null;
  }
}

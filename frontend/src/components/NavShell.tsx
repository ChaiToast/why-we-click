"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Search, X } from "lucide-react";
import { apiFetch, formatTimestamp, SearchHit, HAS_TRANSCRIPTS } from "@/lib/api";
import { useAppContext } from "@/lib/lens";
import { REPO_URL } from "@/lib/site";

const NAV_ITEMS = [
  { href: "/", label: "Play" },
  { href: "/field-guide", label: "Field guide" },
  { href: "/money", label: "Money" },
  { href: "/ventures", label: "Businesses" },
  { href: "/data", label: "Data lab" },
  { href: "/archive", label: "All videos" },
  { href: "/playbooks", label: "PDF briefs" },
];

export function NavShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { openDrawer } = useAppContext();

  const [query, setQuery] = useState("");
  const [searching, setSearching] = useState(false);
  const [results, setResults] = useState<SearchHit[] | null>(null);
  const [searchError, setSearchError] = useState<string | null>(null);

  function clearSearch() {
    setResults(null);
    setSearchError(null);
  }

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    setSearching(true);
    setSearchError(null);
    try {
      setResults(
        await apiFetch<SearchHit[]>(`/api/search?q=${encodeURIComponent(trimmed)}&limit=12`)
      );
    } catch (err) {
      setSearchError(err instanceof Error ? err.message : "Search failed");
    } finally {
      setSearching(false);
    }
  }

  return (
    <div className="min-h-screen flex flex-col">
      <header className="bg-white border-b border-hairline sticky top-0 z-30">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center gap-x-6 gap-y-2">
          <Link href="/" className="font-display text-2xl font-extrabold tracking-tight">
            Why We Click
          </Link>

          <nav className="order-3 lg:order-none w-full lg:w-auto flex flex-wrap gap-1">
            {NAV_ITEMS.map((item) => {
              const active =
                item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={active ? "page" : undefined}
                  className={`px-3 py-1.5 rounded-full whitespace-nowrap font-semibold ${
                    active ? "bg-ink text-white" : "text-inkMuted hover:text-ink hover:bg-paper"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>

          <form onSubmit={handleSearch} className="ml-auto relative w-full sm:w-72" role="search">
            <Search className="w-4 h-4 text-inkMuted absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={searching ? "Searching…" : HAS_TRANSCRIPTS ? "Search what was said" : "Search videos"}
              aria-label={HAS_TRANSCRIPTS ? "Search transcripts" : "Search titles and descriptions"}
              className="w-full bg-paper border border-hairline rounded-full pl-9 pr-3 py-1.5"
            />
          </form>
        </div>

        {(results !== null || searchError) && (
          <div className="border-t border-hairline bg-white">
            <div className="max-w-6xl mx-auto px-4 sm:px-6 py-4">
              <div className="flex items-center justify-between mb-3">
                <p className="text-inkMuted">
                  {searchError
                    ? `Search failed: ${searchError}`
                    : `${results?.length || 0} ${HAS_TRANSCRIPTS ? "moments" : "videos"} matching "${query}"`}
                </p>
                <button
                  onClick={clearSearch}
                  className="inline-flex items-center gap-1 font-semibold hover:text-stage"
                >
                  <X className="w-4 h-4" /> Close
                </button>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 max-h-[340px] overflow-y-auto">
                {results?.map((hit, idx) => (
                  <button
                    key={`${hit.video_id}-${hit.start_sec}-${idx}`}
                    onClick={() => {
                      clearSearch();
                      openDrawer(hit.video_id, Math.floor(hit.start_sec));
                    }}
                    className="text-left rounded-lg border border-hairline p-3 hover:border-stage"
                  >
                    <p className="font-semibold line-clamp-1">{hit.title}</p>
                    <p className="text-sm text-inkMuted tabular-nums">
                      {HAS_TRANSCRIPTS && `at ${formatTimestamp(hit.start_sec)}, `}
                      {hit.upload_date}
                    </p>
                    <p className="text-sm mt-1 line-clamp-2">
                      {HAS_TRANSCRIPTS ? `“${hit.snippet}”` : hit.snippet}
                    </p>
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}
      </header>

      <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-6">{children}</main>

      <footer className="border-t border-hairline bg-white mt-16">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 grid gap-6 md:grid-cols-2 text-inkMuted">
          <div className="space-y-2 max-w-prose">
            <p className="font-display text-lg font-bold text-ink">About the numbers</p>
            <p>
              808 uploads from the @MrBeast channel. A video&apos;s score is its views divided by the
              median of the 10 uploads around it, so 1.0 means typical for its time and 1.25 or more
              means it beat its neighbours. Views are a snapshot from when the data was collected.
              Revenue figures come from published reporting and are labelled with their source.
            </p>
            <p>
              Unofficial research project. Not affiliated with or endorsed by MrBeast or Beast
              Industries. Titles and thumbnails belong to their owners.
            </p>
          </div>
          <div className="space-y-2 max-w-prose md:justify-self-end">
            <p className="font-display text-lg font-bold text-ink">Who made this</p>
            <p>
              An independent case study in attention, distribution and consumer behaviour. The
              code and method are{" "}
              <a href={REPO_URL} className="underline hover:text-ink">open on GitHub</a>. I&apos;m
              open to Entrepreneur-in-Residence, Growth PM and Brand Strategy roles.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}

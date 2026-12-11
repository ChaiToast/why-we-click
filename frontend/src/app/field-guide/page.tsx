"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Check } from "lucide-react";
import { EvidenceKey, EvidenceTag } from "@/components/EvidenceTag";
import { StripPlot } from "@/components/StripPlot";
import { apiFetch, FieldGuideData, ShareStats } from "@/lib/api";
import { Concept, CONCEPTS, pct } from "@/lib/concepts";
import { useAppContext } from "@/lib/lens";

const SHARE_CONCEPTS = ["contrast", "curiosity", "salience", "reciprocity", "helping", "exposure"];

/** How much weight one group's share can bear, in words. */
function verdict(group: ShareStats, base: number) {
  const range = `With ${group.n} videos, the underlying rate could plausibly be anywhere from ${pct(
    group.low
  )} to ${pct(group.high)}.`;
  if (group.n < 20) return `${range} Too few to settle it: treat this as a lead.`;
  if (group.low > base) return `${range} That is above the usual ${pct(base)}.`;
  if (group.high < base) return `${range} That is below the usual ${pct(base)}.`;
  return `${range} That includes the usual ${pct(base)}, so there is no clear difference.`;
}

function ConceptSection({
  concept,
  data,
  onReveal,
}: {
  concept: Concept;
  data: FieldGuideData;
  onReveal: (id: string) => void;
}) {
  const { openDrawer } = useAppContext();
  const q = concept.guess(data);
  const [guess, setGuess] = useState(() => Math.round(((q.min + q.max) / 2 / q.step)) * q.step);
  const [revealed, setRevealed] = useState(false);
  const span = q.max - q.min;
  const miss = Math.abs(guess - q.answer) / span;

  return (
    <section
      id={concept.id}
      className="scroll-mt-32 bg-white rounded-2xl border border-hairline p-5 sm:p-8 space-y-5"
    >
      <header className="space-y-2 max-w-prose">
        <h2 className="font-display text-3xl font-extrabold tracking-tight">{concept.name}</h2>
        <p className="text-xl">{concept.idea}</p>
        <p className="text-sm text-inkMuted">
          {concept.source.cite}. {concept.source.work}
        </p>
      </header>

      <div className="rounded-xl bg-paper p-4 sm:p-5 space-y-3">
        <label htmlFor={`guess-${concept.id}`} className="block font-semibold max-w-prose">
          {q.prompt}
        </label>
        <input
          id={`guess-${concept.id}`}
          type="range"
          min={q.min}
          max={q.max}
          step={q.step}
          value={guess}
          disabled={revealed}
          onChange={(e) => setGuess(Number(e.target.value))}
          className="w-full"
        />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="font-display text-2xl font-bold tabular-nums" aria-live="polite">
            You: {q.format(guess)}
            {revealed && <span className="text-stage reveal"> · Data: {q.format(q.answer)}</span>}
          </p>
          {revealed ? (
            <p className="font-semibold reveal">
              {miss <= 0.05 ? "Very close." : miss <= 0.15 ? "In the neighbourhood." : "Worth a second look."}
            </p>
          ) : (
            <button
              onClick={() => {
                setRevealed(true);
                onReveal(concept.id);
              }}
              className="rounded-full bg-stage text-white font-semibold px-5 py-2 hover:bg-stageDeep"
            >
              Show me
            </button>
          )}
        </div>
      </div>

      {revealed && (
        <div className="reveal space-y-5">
          <div className="space-y-2 max-w-prose">
            <EvidenceTag level="measured" />
            <p className="text-lg">{concept.finding(data)}</p>
            {SHARE_CONCEPTS.includes(concept.id) && (
              <p className="text-inkMuted">
                {verdict(data.groups[concept.id], data.baseline.share ?? 0)}
              </p>
            )}
          </div>

          {concept.id === "confounding" ? (
            <ul className="divide-y divide-hairline border-y border-hairline">
              {data.preroll.cases.map((c) => (
                <li key={c.video_id}>
                  <button
                    onClick={() => openDrawer(c.video_id)}
                    className="w-full text-left py-2 flex gap-3 hover:text-stage"
                  >
                    <span className="tabular-nums text-inkMuted">{c.upload_date.slice(0, 4)}</span>
                    <span className="flex-1">
                      {c.title} <span className="text-inkMuted">({c.entity_name})</span>
                    </span>
                    <span className="tabular-nums font-semibold">{c.rpi.toFixed(2)}x</span>
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <StripPlot points={data.points} group={concept.id} />
          )}

          <div className="grid gap-5 md:grid-cols-2">
            <div className="space-y-2">
              <EvidenceTag level="hypothesis" />
              <p>{concept.hypothesis}</p>
            </div>
            <div className="space-y-2">
              <h3 className="font-display text-lg font-bold">What else could explain it</h3>
              <p>{concept.otherExplanation}</p>
            </div>
          </div>

          <div className="rounded-xl border-2 border-gold bg-gold/10 p-4">
            <h3 className="font-display text-lg font-bold">Where it gets you</h3>
            <p>{concept.inYourLife}</p>
          </div>
        </div>
      )}
    </section>
  );
}

export default function FieldGuidePage() {
  const [data, setData] = useState<FieldGuideData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [seen, setSeen] = useState<Set<string>>(new Set());

  useEffect(() => {
    apiFetch<FieldGuideData>("/api/field-guide")
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Could not load"));
  }, []);

  if (error) {
    return (
      <p className="bg-white rounded-xl border border-accentOwned p-6">
        The Field Guide could not load ({error}). Start the API on port 8000 and refresh.
      </p>
    );
  }
  if (!data) return <p className="p-12 text-center text-inkMuted">Counting the videos…</p>;

  return (
    <div className="space-y-8">
      <header className="space-y-4">
        <h1 className="font-display text-4xl sm:text-5xl font-extrabold tracking-tight max-w-3xl">
          Nine ways your brain reads a thumbnail, a price and a statistic
        </h1>
        <p className="text-lg max-w-prose">
          Guess first, then see what {data.baseline.n} videos since {data.since} actually did.
          Guessing before you look is the quickest way to find out what you assumed.
        </p>
        <EvidenceKey />
      </header>

      <div className="grid gap-6 lg:grid-cols-[14rem_1fr] items-start">
        <nav aria-label="Ideas" className="hidden lg:block sticky top-24 space-y-1">
          <p className="text-sm text-inkMuted px-3 pb-1">
            {seen.size} of {CONCEPTS.length} revealed
          </p>
          {CONCEPTS.map((c) => (
            <a
              key={c.id}
              href={`#${c.id}`}
              className="flex items-center justify-between gap-2 rounded-lg px-3 py-1.5 hover:bg-white"
            >
              <span>{c.name}</span>
              {seen.has(c.id) && <Check className="w-4 h-4 text-accentZero shrink-0" />}
            </a>
          ))}
        </nav>

        <div className="space-y-6 min-w-0">
          {CONCEPTS.map((concept) => (
            <ConceptSection
              key={concept.id}
              concept={concept}
              data={data}
              onReveal={(id) => setSeen((s) => new Set(s).add(id))}
            />
          ))}
          <div className="text-inkMuted max-w-prose space-y-2">
            <p>
              These comparisons are not experiments. Several features were checked, so a gap or two
              could appear by luck alone.
            </p>
            <p>
              <Link href="/" className="text-stage font-semibold underline">
                Now test your eye in the game
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

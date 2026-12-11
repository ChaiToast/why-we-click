"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { apiFetch, assetUrl, formatCompactNumber, GameData, GameOption, HAS_TRANSCRIPTS } from "@/lib/api";
import { pct } from "@/lib/concepts";
import { useAppContext } from "@/lib/lens";

const ROUNDS = 8;

/** `concept` is the Field Guide section that discusses the reason, if one does. */
const FEATURE_META: Record<string, { concept?: string; label: string; short: string }> = {
  contrast: { concept: "contrast", label: "a “$X vs $Y” contrast", short: "Price contrasts" },
  curiosity: { concept: "curiosity", label: "an open ending (last to, survive, N days)", short: "Open endings" },
  salience: { concept: "salience", label: "a dollar figure or “million”", short: "Money in the title" },
  reciprocity: { concept: "reciprocity", label: "a giveaway or donation", short: "Giveaways" },
  helping: { concept: "helping", label: "a story about helping someone", short: "Helping stories" },
  crowd: { concept: "helping", label: "a count of 100 or more", short: "Big counts" },
  stakes: { label: "something to win or keep", short: "Something to win" },
  extreme: { label: "an absolute (every, only, never)", short: "Absolutes" },
  danger: { label: "danger in the title", short: "Danger" },
  first_person: { label: "“I” in the title", short: "“I” titles" },
  famous: { label: "a famous name or streamers", short: "Famous names" },
  superlative: { label: "a “biggest” or “most” claim", short: "“Biggest” claims" },
};

/** Win shares inside this band are too close to a coin flip to explain a result. */
const FLAT = 0.05;
/** The most reasons one reveal lists, strongest first. */
const MAX_REASONS = 3;

const minutes = (seconds: number) => `${Math.max(1, Math.round(seconds / 60))} min`;

/** What differs between the two, and which way each difference usually leans. */
function reasons(winner: GameOption, loser: GameOption, rates: GameData["win_rates"]) {
  const titles = Object.keys(FEATURE_META)
    .filter((f) => winner.features.includes(f) !== loser.features.includes(f))
    .map((key) => {
      const onWinner = winner.features.includes(key);
      return {
        key,
        text: `The ${onWinner ? "winner" : "other one"} had ${FEATURE_META[key].label}.`,
        onWinner,
        rate: rates[key],
        subject: "such titles",
      };
    })
    .filter((r) => r.rate?.win_share !== null && r.rate?.win_share !== undefined)
    .sort((a, b) => Math.abs(b.rate.win_share! - 0.5) - Math.abs(a.rate.win_share! - 0.5));
  const shown = titles.slice(0, MAX_REASONS);

  // Running time almost always differs, so a pair with alike titles still gets something.
  if (shown.length < 2 && winner.duration !== loser.duration && rates.longer?.win_share != null) {
    const onWinner = winner.duration > loser.duration;
    shown.push({
      key: "longer",
      text: `The ${onWinner ? "winner" : "other one"} ran longer (${minutes(
        Math.max(winner.duration, loser.duration)
      )} against ${minutes(Math.min(winner.duration, loser.duration))}).`,
      onWinner,
      rate: rates.longer,
      subject: "the longer video",
    });
  }
  return shown;
}

type Reason = ReturnType<typeof reasons>[number];

/** +1 if the usual lean favoured the winner, -1 if it favoured the loser, 0 if neither. */
function lean(r: Reason) {
  const share = r.rate.win_share!;
  if (Math.abs(share - 0.5) <= FLAT) return 0;
  return share > 0.5 === r.onWinner ? 1 : -1;
}

/** "the one clue", "both clues", "all three clues" for the clues listed below a reveal. */
const CLUES = ["no clues", "the one clue", "both clues", "all three clues"];
const WORD = ["no", "one", "two", "three"];

/** One line on whether the clues below pointed to the winner, with how many went each way. */
function summary(list: Reason[]) {
  const leans = list.map(lean);
  const toWinner = leans.filter((l) => l === 1).length;
  const toOther = leans.filter((l) => l === -1).length;
  if (toWinner + toOther === 0)
    return "None of the clues we track gave either video a real edge here. The thumbnails may have decided it, and we don't score those.";
  if (toOther === 0) {
    const which = toWinner === list.length ? CLUES[toWinner] : `${WORD[toWinner]} of the ${WORD[list.length]} clues`;
    return `This one went to form: ${which} below pointed to the winner.`;
  }
  if (toWinner === 0) {
    const which = toOther === list.length ? CLUES[toOther] : `${WORD[toOther]} of the ${WORD[list.length]} clues`;
    return `This one was an upset: ${which} below pointed to the other video.`;
  }
  return `The clues disagreed: ${WORD[toWinner]} pointed to the winner and ${WORD[toOther]} to the other video.`;
}

interface Pick {
  picked: GameOption;
  other: GameOption;
  correct: boolean;
}

/** Counts up to the real number once, so the reveal lands. */
function CountUp({ value }: { value: number }) {
  const [shown, setShown] = useState(0);
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setShown(value);
      return;
    }
    let frame = 0;
    const start = performance.now();
    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / 700);
      setShown(value * (1 - Math.pow(1 - t, 3)));
      if (t < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [value]);
  return <>{formatCompactNumber(Math.round(shown))}</>;
}

/** What you leaned on across the rounds: the part that is about you. */
function habits(picks: Pick[]) {
  const rows = Object.entries(FEATURE_META).map(([key, meta]) => {
    const relevant = picks.filter(
      (p) => p.picked.features.includes(key) !== p.other.features.includes(key)
    );
    return {
      key,
      label: meta.short,
      concept: meta.concept,
      chose: relevant.filter((p) => p.picked.features.includes(key)).length,
      of: relevant.length,
    };
  });
  const money = picks.filter(
    (p) => p.picked.money !== null && p.other.money !== null && p.picked.money !== p.other.money
  );
  rows.push({
    key: "bigger",
    label: "The bigger dollar figure",
    concept: "salience",
    chose: money.filter((p) => p.picked.money! > p.other.money!).length,
    of: money.length,
  });
  // The comparisons you met most often say the most about you.
  return rows.filter((r) => r.of > 0).sort((a, b) => b.of - a.of).slice(0, 6);
}

export function Game() {
  const { openDrawer } = useAppContext();
  const [game, setGame] = useState<GameData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [index, setIndex] = useState(0);
  const [picks, setPicks] = useState<Pick[]>([]);
  const [pickedId, setPickedId] = useState<string | null>(null);
  const nextRef = useRef<HTMLButtonElement>(null);

  const deal = useCallback(() => {
    setGame(null);
    setError(null);
    setIndex(0);
    setPicks([]);
    setPickedId(null);
    apiFetch<GameData>(`/api/game?rounds=${ROUNDS}`)
      .then(setGame)
      .catch((e) => setError(e instanceof Error ? e.message : "Could not load"));
  }, []);

  useEffect(deal, [deal]);

  const round = game?.rounds[index];
  const done = !!game && game.rounds.length > 0 && index >= game.rounds.length;

  const choose = useCallback(
    (option: GameOption) => {
      if (!round || pickedId) return;
      const other = round.options.find((o) => o.video_id !== option.video_id)!;
      setPickedId(option.video_id);
      setPicks((p) => [...p, { picked: option, other, correct: option.video_id === round.winner_id }]);
    },
    [round, pickedId]
  );

  useEffect(() => {
    if (pickedId) nextRef.current?.focus({ preventScroll: true });
  }, [pickedId]);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      const target = e.target as HTMLElement;
      if (target.closest?.("input, textarea, select") || e.metaKey || e.ctrlKey || e.altKey) return;
      if (!round || pickedId) return;
      if (e.key === "1" || e.key === "ArrowLeft") choose(round.options[0]);
      if (e.key === "2" || e.key === "ArrowRight") choose(round.options[1]);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [round, pickedId, choose]);

  const score = picks.filter((p) => p.correct).length;
  let streak = 0;
  for (let i = picks.length - 1; i >= 0 && picks[i].correct; i--) streak++;

  function share() {
    const site = window.location.hostname === "localhost" ? "" : ` ${window.location.origin}${assetUrl("")}`;
    const text = `I called ${score} of ${game!.rounds.length} on which MrBeast video got more views. A coin gets ${
      game!.rounds.length / 2
    }.${site}`;
    window.open(
      `https://twitter.com/intent/tweet?text=${encodeURIComponent(text)}`,
      "_blank",
      "noopener,noreferrer"
    );
  }

  const winnerOpt = round?.options.find((o) => o.video_id === round.winner_id);
  const loserOpt = round?.options.find((o) => o.video_id !== round.winner_id);
  const why = winnerOpt && loserOpt && game ? reasons(winnerOpt, loserOpt, game.win_rates) : [];

  return (
    <section className="on-stage rounded-3xl bg-stage text-white p-5 sm:p-8 space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-2">
          <h2 className="font-display text-4xl sm:text-5xl font-extrabold tracking-tight">
            Which one got more views?
          </h2>
          <p className="text-lg text-white/85 max-w-prose">
            Two real MrBeast uploads from the same few weeks. Pick the one you think won, then see
            which patterns in the titles pointed to it.
          </p>
        </div>
        {game && !done && (
          <div className="sm:text-right tabular-nums">
            <div className="font-display text-3xl font-extrabold">
              {score}
              <span className="text-white/60">/{picks.length}</span>
            </div>
            <div className="text-gold font-semibold">
              {streak >= 2 ? `${streak} in a row` : `Round ${index + 1} of ${game.rounds.length}`}
            </div>
          </div>
        )}
      </div>

      {error && (
        <p className="rounded-xl bg-white text-ink p-5">
          The game could not load ({error}).{" "}
          <button onClick={deal} className="underline font-semibold text-stage">
            Try again
          </button>
        </p>
      )}
      {!game && !error && <p className="py-24 text-center text-white/80">Picking eight pairs of videos…</p>}
      {game && game.rounds.length === 0 && (
        <p className="py-24 text-center text-white/80">
          There are not enough videos to make pairs yet. Run the ingestion scripts first.
        </p>
      )}

      {round && !done && (
        <>
          <div className="grid gap-4 md:grid-cols-2">
            {round.options.map((option, i) => {
              const won = option.video_id === round.winner_id;
              const mine = option.video_id === pickedId;
              return (
                <button
                  key={option.video_id}
                  onClick={() => (pickedId ? openDrawer(option.video_id) : choose(option))}
                  className={`group flex flex-col text-left rounded-2xl bg-white text-ink overflow-hidden border-4 transition-transform ${
                    !pickedId
                      ? "border-transparent hover:-translate-y-1 hover:border-gold hover:shadow-lift"
                      : won
                      ? "border-gold"
                      : "border-transparent opacity-70"
                  }`}
                >
                  <img
                    src={option.thumbnail_url}
                    alt=""
                    className="w-full aspect-video object-cover bg-paperAlt"
                  />
                  <span className="block p-4 space-y-2">
                    <span className="block font-display text-xl font-bold leading-snug">
                      {option.title}
                    </span>
                    {pickedId ? (
                      <span className="flex items-center justify-between gap-3 reveal">
                        <span className="font-display text-3xl font-extrabold tabular-nums">
                          <CountUp value={option.views} />
                        </span>
                        <span className="text-sm font-semibold text-right">
                          {won && <span className="block rounded-full bg-gold px-3 py-0.5">Won</span>}
                          {mine && <span className="block text-inkMuted">Your pick</span>}
                        </span>
                      </span>
                    ) : (
                      <span className="block text-sm text-inkMuted">
                        Pick this one (press {i + 1})
                      </span>
                    )}
                  </span>
                </button>
              );
            })}
          </div>

          {pickedId && (
            <div className="rounded-2xl bg-stageDeep p-5 space-y-3 reveal" aria-live="polite">
              <p className="font-display text-2xl font-bold">
                {pickedId === round.winner_id ? "Good eye." : "It went the other way."}
              </p>
              <p className="text-white/85 max-w-prose">{summary(why)}</p>
              <ul className="space-y-2 max-w-3xl">
                {why.map((r) => (
                  <li key={r.key}>
                    {r.text} Across {r.rate.pairs} pairs like that, {r.subject} won{" "}
                    {pct(r.rate.win_share)}
                    {lean(r) === 0
                      ? ", close to a coin flip, so this clue doesn't point either way"
                      : lean(r) === 1
                        ? ", so this clue pointed to the winner"
                        : ", so this clue pointed to the other video"}
                    .{" "}
                    {FEATURE_META[r.key]?.concept && (
                      <Link
                        href={`/field-guide#${FEATURE_META[r.key].concept}`}
                        className="text-gold font-semibold underline"
                      >
                        Why that might be
                      </Link>
                    )}
                  </li>
                ))}
              </ul>
              <div className="flex flex-wrap items-center gap-3 pt-1">
                <button
                  ref={nextRef}
                  onClick={() => {
                    setIndex((i) => i + 1);
                    setPickedId(null);
                  }}
                  className="rounded-full bg-gold text-ink font-bold px-6 py-2"
                >
                  {index + 1 === game.rounds.length ? "See my result" : "Next pair"}
                </button>
                <span className="text-sm text-white/70">
                  Select a video to {HAS_TRANSCRIPTS ? "see its transcript" : "watch it"}.
                </span>
              </div>
            </div>
          )}
        </>
      )}

      {done && (
        <div className="reveal grid gap-6 lg:grid-cols-2 rounded-2xl bg-white text-ink p-5 sm:p-8">
          <div className="space-y-4">
            <p className="font-display text-6xl font-extrabold tabular-nums">
              {score}
              <span className="text-inkMuted">/{game.rounds.length}</span>
            </p>
            <p className="text-lg max-w-prose">
              A coin would average {game.rounds.length / 2}. With only {game.rounds.length} rounds,
              luck can move your score a lot, so play again before you believe it.
            </p>
            <div className="flex flex-wrap gap-3">
              <button onClick={deal} className="rounded-full bg-stage text-white font-bold px-6 py-2">
                Play again
              </button>
              <button onClick={share} className="rounded-full border-2 border-ink font-bold px-6 py-2">
                Share on X
              </button>
              <Link href="/field-guide" className="rounded-full px-4 py-2 font-bold text-stage underline">
                Read the field guide
              </Link>
            </div>
          </div>
          <div className="space-y-3">
            <h2 className="font-display text-2xl font-bold">What you leaned toward</h2>
            {habits(picks).length === 0 ? (
              <p className="text-inkMuted">Your pairs did not differ on anything this game tracks.</p>
            ) : (
              <ul className="space-y-3">
                {habits(picks).map((h) => (
                  <li key={h.key}>
                    <Link
                      href={h.concept ? `/field-guide#${h.concept}` : "/field-guide"}
                      className="flex justify-between gap-3 hover:text-stage"
                    >
                      <span>{h.label}</span>
                      <span className="tabular-nums font-semibold">
                        picked {h.chose} of {h.of}
                      </span>
                    </Link>
                    <span className="block h-2 rounded-full bg-paperAlt">
                      <span
                        className="block h-2 rounded-full bg-stage"
                        style={{ width: `${(h.chose / h.of) * 100}%` }}
                      />
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
      <p className="text-sm text-white/70">
        Pairs are from 2018 onwards, within 45 days of each other, with at least 35% difference in
        views. Titles and thumbnails are as they appear today and may have changed since upload. The
        percentages are patterns from this one channel, not proof of cause.
      </p>
    </section>
  );
}

import Link from "next/link";
import { Game } from "@/components/Game";
import { JsonLd } from "@/components/JsonLd";
import { fieldGuideNumbers } from "@/lib/buildData";
import type { FieldGuideData } from "@/lib/api";

const pct = (x: number | null | undefined) => `${Math.round((x ?? 0) * 100)}%`;

function findings(d: FieldGuideData) {
  const w = d.win_rates;
  return [
    {
      title: "Hide the ending and people click",
      body: `Titles that leave the outcome open, like “Last to leave…” or “Survive 24 hours…”, beat a similar upload from the same weeks ${pct(
        w.curiosity?.win_share
      )} of the time across ${w.curiosity?.pairs} pairs.`,
      href: "/field-guide#curiosity",
      link: "Why the curiosity gap works",
    },
    {
      title: "Money in the title is a coin flip",
      body: `${d.survivorship.top_with_money} of the ${d.survivorship.top_n} most-viewed videos since ${d.since} put a dollar figure in the title. Head to head against a similar upload, the money title won ${pct(
        w.salience?.win_share
      )} of the time. A list of winners hides the losers that did the same thing.`,
      href: "/field-guide#survivorship",
      link: "See the survivorship trap",
    },
    {
      title: "Doing good gets fewer clicks",
      body: `Videos about helping people, like curing blindness or building wells, scored ${d.groups.helping.median_rpi?.toFixed(
        2
      )}x the uploads around them. ${d.helping.below_year_median} of ${d.groups.helping.n} drew fewer views than the middle video of their year.`,
      href: "/field-guide#helping",
      link: "Why one person beats a million",
    },
  ];
}

const AUDIENCES = [
  {
    who: "Marketers and creators",
    what: "Which title patterns win head to head, where brand mentions sit inside a video, and how sponsored videos did against the rest.",
    href: "/data?lens=operators",
    cta: "Open the data lab",
  },
  {
    who: "Founders",
    what: "Why the videos lose money and the chocolate makes it, and how many viewers have to buy before a $3 million video pays for itself.",
    href: "/money",
    cta: "Follow the money",
  },
  {
    who: "Investors",
    what: "How a YouTube channel became a consumer company valued at about $5 billion, venture by venture, with every figure sourced.",
    href: "/ventures",
    cta: "See the businesses",
  },
  {
    who: "Anyone curious about people",
    what: "Nine ideas from psychology and behavioural economics, from anchoring to survivorship bias, each tested on real data. Guess first.",
    href: "/field-guide",
    cta: "Read the field guide",
  },
];

function faq(d: FieldGuideData | null) {
  const w = d?.win_rates;
  return [
    {
      q: "Why do MrBeast's videos get so many views?",
      a: `Most of the total comes from the size of the channel, which no title can explain. What this project can show is which of his own videos beat the ones released around them. The clearest pattern is the open ending: titles such as “Last to leave” or “Survive 24 hours” beat a similar upload from the same weeks${
        w ? ` ${pct(w.curiosity?.win_share)} of the time across ${w.curiosity?.pairs} pairs` : " most of the time"
      }.`,
    },
    {
      q: "Does putting money in a YouTube title get more views?",
      a: `Not on this channel. ${
        d
          ? `${d.survivorship.top_with_money} of the ${d.survivorship.top_n} most-viewed videos have a dollar figure in the title, but against a similar upload without one, the money title won ${pct(w?.salience?.win_share)} of ${w?.salience?.pairs} matchups.`
          : "Many top videos have a dollar figure in the title, but against a similar upload without one, the money title wins about half the time."
      } That gap between the top list and the matchups is survivorship bias.`,
    },
    {
      q: "What is the curiosity gap?",
      a: "The pull you feel when you can see there is something you don't know yet, described by the psychologist George Loewenstein in 1994. A title that states the contest but hides the result creates one, and the only way to close it is to watch.",
    },
    {
      q: "How does MrBeast make money?",
      a: "Mostly from products, not videos. Investor documents reported by Bloomberg in March 2025 showed Feastables chocolate making about $250 million in 2024 sales and more than $20 million in profit, while the media business had similar sales and lost almost $80 million. The company's CEO calls the content a marketing investment in everything else it does.",
    },
    {
      q: "Do videos about helping people do well on YouTube?",
      a: `They get fewer views than the videos around them.${
        d
          ? ` On this channel they scored ${d.groups.helping.median_rpi?.toFixed(2)}x their neighbours, and ${d.helping.below_year_median} of ${d.groups.helping.n} drew fewer views than the middle video of their year.`
          : ""
      } One likely reason is that the title gives away the happy ending, so there is nothing left to find out.`,
    },
    {
      q: "How is a video's score worked out?",
      a: "A video's views divided by the median views of the 10 uploads around it. A score of 1.0 is typical for its time; 1.25 or more counts as beating its neighbours. Comparing with neighbours removes most of the channel's growth, so a 2019 video and a 2024 video can be judged on the same scale.",
    },
    {
      q: "Is Why We Click affiliated with MrBeast?",
      a: "No. It is an independent, unofficial research project. It is not affiliated with or endorsed by MrBeast or Beast Industries, and the code is open source.",
    },
  ];
}

export default async function HomePage() {
  const data = await fieldGuideNumbers();
  const questions = faq(data);

  return (
    <div className="space-y-14">
      <JsonLd
        data={{
          "@context": "https://schema.org",
          "@type": "FAQPage",
          mainEntity: questions.map((f) => ({
            "@type": "Question",
            name: f.q,
            acceptedAnswer: { "@type": "Answer", text: f.a },
          })),
        }}
      />

      <header className="space-y-4 max-w-3xl">
        <h1 className="font-display text-4xl sm:text-6xl font-extrabold tracking-tight leading-[1.05]">
          What 808 MrBeast videos reveal about why people click
        </h1>
        <p className="text-xl max-w-prose">
          Most advice on going viral studies the winners and copies whatever they share. This
          project compares every upload with the ones released around it, so you can see which
          habits actually win and which only look like they do.
        </p>
        <p className="text-lg text-inkMuted max-w-prose">
          Start with the game: eight rounds, two real videos each. Pick the one that got more
          views, then see what your gut was reacting to.
        </p>
      </header>

      <Game />

      {data && (
        <section aria-labelledby="findings" className="space-y-5">
          <h2 id="findings" className="font-display text-3xl font-extrabold tracking-tight">
            Three things the data says
          </h2>
          <div className="grid gap-6 md:grid-cols-3">
            {findings(data).map((f) => (
              <article key={f.title} className="bg-white rounded-2xl border border-hairline p-5 space-y-2">
                <h3 className="font-display text-xl font-bold">{f.title}</h3>
                <p>{f.body}</p>
                <Link href={f.href} className="inline-block font-semibold text-stage underline">
                  {f.link}
                </Link>
              </article>
            ))}
          </div>
          <p className="text-sm text-inkMuted max-w-prose">
            A video can appear in several pairs, so pair counts overstate how much evidence there
            is. These are patterns from one channel, not proof of cause.
          </p>
        </section>
      )}

      <section aria-labelledby="audiences" className="space-y-5">
        <h2 id="audiences" className="font-display text-3xl font-extrabold tracking-tight">
          What you can take from it
        </h2>
        <div className="grid gap-6 sm:grid-cols-2">
          {AUDIENCES.map((a) => (
            <Link
              key={a.who}
              href={a.href}
              className="group block border-t-4 border-ink pt-4 space-y-1"
            >
              <h3 className="font-display text-2xl font-bold group-hover:text-stage">{a.who}</h3>
              <p className="text-inkMuted">{a.what}</p>
              <span className="inline-block font-semibold text-stage">{a.cta}</span>
            </Link>
          ))}
        </div>
      </section>

      <section aria-labelledby="faq" className="space-y-4 max-w-3xl">
        <h2 id="faq" className="font-display text-3xl font-extrabold tracking-tight">
          Questions people ask
        </h2>
        <div className="divide-y divide-hairline border-y border-hairline">
          {questions.map((f) => (
            <details key={f.q} className="group py-4">
              <summary className="cursor-pointer font-display text-xl font-bold list-none flex justify-between gap-4">
                {f.q}
                <span aria-hidden className="text-stage group-open:rotate-45 transition-transform">
                  +
                </span>
              </summary>
              <p className="mt-2 max-w-prose">{f.a}</p>
            </details>
          ))}
        </div>
      </section>
    </div>
  );
}

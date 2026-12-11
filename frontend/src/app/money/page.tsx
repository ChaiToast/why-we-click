import type { Metadata } from "next";
import Link from "next/link";
import { JsonLd } from "@/components/JsonLd";

export const metadata: Metadata = {
  title: "How MrBeast makes money: videos vs chocolate",
  description:
    "In 2024 Feastables made ~$250M in sales and $20M+ profit while MrBeast's media business lost ~$80M. The sourced numbers, and what they teach about markets.",
  alternates: { canonical: "/money/" },
};

const FORTUNE =
  "https://fortune.com/2025/03/11/youtube-biggest-star-mrbeast-makes-more-money-chocolate-videos/";

type Kind = "Reported result" | "Reported estimate" | "Company projection";

const FIGURES: { figure: string; what: string; kind: Kind; from: string }[] = [
  {
    figure: "$250M",
    what: "About what Feastables chocolate sold in 2024, with more than $20 million in profit.",
    kind: "Reported result",
    from: "Investor documents, reported by Bloomberg",
  },
  {
    figure: "−$80M",
    what: "Almost what the media business (YouTube and the Amazon show) lost in 2024, on sales about the same size as Feastables'.",
    kind: "Reported result",
    from: "Investor documents, reported by Bloomberg",
  },
  {
    figure: "−$60M",
    what: "Almost what Beast Industries lost as a whole in 2024, its third losing year in a row.",
    kind: "Reported result",
    from: "Bloomberg",
  },
  {
    figure: "$3–4M",
    what: "Average cost of one main-channel video.",
    kind: "Reported estimate",
    from: "People familiar with the company's finances, via Bloomberg",
  },
  {
    figure: "$5B",
    what: "Approximate valuation after a $300 million round led by Alpha Wave in 2024, up from about $1.5 billion a few months before. The company had raised more than $450 million over four years.",
    kind: "Reported estimate",
    from: "People familiar with the terms, via Bloomberg",
  },
  {
    figure: "$100M",
    what: "Roughly what Amazon paid to make season one of Beast Games. Spending went past it, and MrBeast has said he lost tens of millions of dollars on the show.",
    kind: "Reported result",
    from: "Bloomberg; MrBeast on the Diary of a CEO podcast",
  },
  {
    figure: "$300M",
    what: "Approximate profit the company projected for 2026, after cutting about $100 million of costs in 2025. Feastables was forecast to triple, with media falling to about a fifth of sales.",
    kind: "Company projection",
    from: "Company forecasts made in early 2025, via Bloomberg",
  },
];

const LESSONS = [
  {
    title: "The cheapest advert is one people choose to watch",
    body: "Most consumer brands rent attention: they pay for every ad view. Beast Industries makes videos people seek out, then sells to the audience they gather. The videos lose money as a business and act as the marketing budget for the ones that make it. The CEO describes content as a marketing investment in everything else the company does.",
  },
  {
    title: "Judge a segment by what it does for the whole",
    body: "On its own, the media business looks like an $80 million mistake. Counted as the cost of finding chocolate buyers, it may be a bargain: a brand that sells for $250 million a year without a conventional ad budget. Whether it is depends on how many sales the videos actually cause, which nobody outside the company can measure.",
  },
  {
    title: "Familiarity is what gets cashed in at the shelf",
    body: "Someone who has seen a wrapper in a dozen videos meets it in a shop as something they already know. Psychologists call the pull of the familiar mere exposure. It is a likely reason a creator brand can sell in shops, but views alone cannot prove it.",
    href: "/field-guide#exposure",
    link: "Mere exposure, tested on the data",
  },
  {
    title: "A valuation is a bet on the future",
    body: "Investors valued a company that had lost money three years running at about $5 billion. They were not paying for 2024 profits. They were paying for an audience that can be pointed at new products, and for projections that are not results until they arrive.",
  },
  {
    title: "Check which number is anchoring you",
    body: "Headlines lead with the biggest figure: $5 billion, $100 million, $250 million. Before you react, ask whether it is sales or profit, a result or a forecast, and who reported it. The same instinct that makes a big number in a title feel important works on business news.",
    href: "/field-guide#contrast",
    link: "How anchoring works",
  },
];

export default function MoneyPage() {
  return (
    <article className="space-y-12">
      <JsonLd
        data={{
          "@context": "https://schema.org",
          "@type": "Article",
          headline: "How MrBeast makes money: the videos lose it, the chocolate makes it",
          about: ["Beast Industries", "Feastables", "Creator economy", "Customer acquisition"],
          citation: FORTUNE,
        }}
      />

      <header className="space-y-4 max-w-3xl">
        <h1 className="font-display text-4xl sm:text-6xl font-extrabold tracking-tight leading-[1.05]">
          The videos lose money. The chocolate makes it.
        </h1>
        <p className="text-xl max-w-prose">
          In 2024, YouTube&apos;s biggest channel lost almost $80 million making videos, while its
          chocolate bar made more than $20 million in profit. Here are the reported numbers behind
          Beast Industries, what kind of number each one is, and what they teach about markets and
          the choices people make in them.
        </p>
      </header>

      <section aria-labelledby="numbers" className="space-y-5">
        <h2 id="numbers" className="font-display text-3xl font-extrabold tracking-tight">
          The reported numbers
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FIGURES.map((f) => (
            <div key={f.what} className="bg-white rounded-2xl border border-hairline p-5 space-y-2">
              <p className="font-display text-4xl font-extrabold tabular-nums">{f.figure}</p>
              <p>{f.what}</p>
              <p className="text-sm text-inkMuted">
                <span
                  className={`font-semibold ${f.kind === "Company projection" ? "text-accentOwned" : "text-ink"}`}
                >
                  {f.kind}.
                </span>{" "}
                {f.from}.
              </p>
            </div>
          ))}
        </div>
        <p className="text-sm text-inkMuted max-w-prose">
          Beast Industries is private and does not publish audited accounts. These figures come from
          investor documents and people familiar with them, as reported by Bloomberg in March 2025
          (<a href={FORTUNE} className="underline">republished by Fortune</a>). Other outlets have
          reported different totals. The projections were made in early 2025; this page does not
          say whether they were met.
        </p>
      </section>

      <section aria-labelledby="payback" className="space-y-4 max-w-3xl">
        <h2 id="payback" className="font-display text-3xl font-extrabold tracking-tight">
          When does a $3.5 million video pay for itself?
        </h2>
        <p className="text-lg">
          Take a video in the middle of the reported cost range. The typical main-channel video from
          2024 to 2026 drew about 206 million views. If each chocolate order leaves $4 of profit after
          costs, about <strong>875,000</strong> viewers would have to buy to cover the video from first
          orders alone: roughly <strong>4 in every 1,000</strong>.
        </p>
        <p className="text-inkMuted">
          The views come from this data; the $4 is an assumption, not a reported figure. Repeat buyers, shop sales and
          sponsorship money would all lower the bar; viewers who would have bought anyway would
          raise it.
        </p>
        <Link
          href="/data?lens=founders"
          className="inline-block rounded-full bg-stage text-white font-semibold px-5 py-2 hover:bg-stageDeep"
        >
          Try your own numbers in the simulator
        </Link>
      </section>

      <section aria-labelledby="lessons" className="space-y-5">
        <h2 id="lessons" className="font-display text-3xl font-extrabold tracking-tight">
          What it teaches about markets and choices
        </h2>
        <div className="grid gap-6 md:grid-cols-2">
          {LESSONS.map((l) => (
            <div key={l.title} className="border-t-4 border-ink pt-4 space-y-2">
              <h3 className="font-display text-2xl font-bold">{l.title}</h3>
              <p>{l.body}</p>
              {l.href && (
                <Link href={l.href} className="inline-block font-semibold text-stage underline">
                  {l.link}
                </Link>
              )}
            </div>
          ))}
        </div>
      </section>

      <section aria-labelledby="limits" className="space-y-3 max-w-3xl">
        <h2 id="limits" className="font-display text-3xl font-extrabold tracking-tight">
          What these numbers cannot tell you
        </h2>
        <p>
          This project measures views. It does not see sales, so it cannot say which videos sold
          chocolate, or whether a viewer who bought a bar would have bought it anyway. The{" "}
          <Link href="/ventures" className="text-stage font-semibold underline">
            businesses page
          </Link>{" "}
          shows which videos promoted each venture and how those videos did against their
          neighbours. That is a record of what was promoted, not proof of what it earned.
        </p>
      </section>
    </article>
  );
}

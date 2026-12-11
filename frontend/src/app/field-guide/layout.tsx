import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "9 psychology ideas behind clicks, tested",
  description:
    "Anchoring, the curiosity gap, survivorship bias and six more ideas from behavioural economics, each tested on MrBeast's videos. Guess, then see the data.",
  alternates: { canonical: "/field-guide/" },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <div className="space-y-6">
      <header className="space-y-4">
        <h1 className="font-display text-4xl sm:text-5xl font-extrabold tracking-tight max-w-3xl">
          Nine psychology ideas behind what we click, tested on real data
        </h1>
        <p className="text-lg max-w-prose">
          Each idea comes with the research it started in, what MrBeast&apos;s videos show, what else
          could explain the result, and where the same pull shows up when you shop, invest or
          scroll. Guess before you look: the gap between your guess and the data is the lesson.
        </p>
      </header>
      {children}
    </div>
  );
}

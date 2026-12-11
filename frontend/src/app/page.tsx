import Link from "next/link";
import { Game } from "@/components/Game";

const NEXT_STOPS = [
  {
    href: "/field-guide",
    title: "Learn the nine ideas",
    body: "Anchoring, the curiosity gap, survivorship bias and more. Guess each result before you see it.",
  },
  {
    href: "/data",
    title: "Open the data lab",
    body: "Every upload plotted against its neighbours, brand mentions by position, and a unit economics simulator.",
  },
  {
    href: "/ventures",
    title: "Follow the businesses",
    body: "How the channel moved from sponsorships to brands it owns, with sourced milestones.",
  },
];

export default function HomePage() {
  return (
    <div className="space-y-10">
      <Game />
      <section className="grid gap-6 md:grid-cols-3">
        {NEXT_STOPS.map((s) => (
          <Link key={s.href} href={s.href} className="group block border-t-4 border-ink pt-4">
            <h2 className="font-display text-2xl font-bold group-hover:text-stage">{s.title}</h2>
            <p className="text-inkMuted mt-1">{s.body}</p>
          </Link>
        ))}
      </section>
    </div>
  );
}

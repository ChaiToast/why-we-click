import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "MrBeast data lab: 808 videos scored",
  description:
    "808 MrBeast videos scored against the uploads around them, sponsored versus own-brand videos, and a simulator for what a creator audience is worth.",
  alternates: { canonical: "/data/" },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <div className="space-y-4">
      <header className="space-y-3">
        <h1 className="font-display text-4xl font-extrabold tracking-tight">
          Data lab: every upload, scored against its neighbours
        </h1>
        <p className="text-lg max-w-prose">
          Plot all 808 videos, compare sponsored and own-brand videos, and test what a creator
          audience could be worth to a product with your own numbers.
        </p>
      </header>
      {children}
    </div>
  );
}

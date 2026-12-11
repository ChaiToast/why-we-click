import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "All 808 MrBeast videos, scored",
  description:
    "Every upload on the @MrBeast channel with its views, its score against neighbouring uploads and the brands it mentions. Filter by year, performance or type of brand deal.",
  alternates: { canonical: "/archive/" },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return children;
}

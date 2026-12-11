import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "MrBeast's businesses and how they grew",
  description:
    "How a YouTube channel became a consumer company. Every Beast Industries venture, the videos that promoted it, how those videos performed, and sourced milestones.",
  alternates: { canonical: "/ventures/" },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return children;
}

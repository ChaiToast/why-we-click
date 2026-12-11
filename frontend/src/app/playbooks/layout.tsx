import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Free PDF briefs on attention and brands",
  description:
    "Seven short briefs built from 808 MrBeast videos, each with a worksheet to use on your own product or channel. Where the data cannot support a conclusion, they say so.",
  alternates: { canonical: "/playbooks/" },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return children;
}

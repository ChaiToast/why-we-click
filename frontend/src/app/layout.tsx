import type { Metadata } from "next";
import { Bricolage_Grotesque, Source_Sans_3 } from "next/font/google";
import { Suspense } from "react";
import "./globals.css";
import { NavShell } from "@/components/NavShell";
import { VideoDrawer } from "@/components/VideoDrawer";
import { AppProvider } from "@/lib/lens";

const display = Bricolage_Grotesque({
  subsets: ["latin"],
  variable: "--font-display",
  display: "swap",
});

const body = Source_Sans_3({
  subsets: ["latin"],
  variable: "--font-body",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Why We Click: the psychology of attention, using MrBeast's videos",
  description:
    "An unofficial case study of 808 MrBeast uploads. Guess which video won, then learn the psychology, consumer behaviour and thinking traps behind your guess.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${display.variable} ${body.variable}`}>
      <body className="font-sans antialiased">
        <Suspense fallback={<div className="min-h-screen bg-paper p-8 text-inkMuted">Loading…</div>}>
          <AppProvider>
            <NavShell>{children}</NavShell>
            <VideoDrawer />
          </AppProvider>
        </Suspense>
      </body>
    </html>
  );
}

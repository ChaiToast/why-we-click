"use client";

import { usePathname, useRouter } from "next/navigation";
import React, { createContext, useCallback, useContext, useEffect, useState } from "react";

export type PersonaLens = "founders" | "vcs" | "operators";

export const PERSONA_META: Record<
  PersonaLens,
  {
    label: string;
    short: string;
    defaultLabTab: "cac" | "hooks" | "flywheel";
    thesisLead: string;
    focusCallout: string;
  }
> = {
  founders: {
    label: "Founders",
    short: "Founders",
    defaultLabTab: "cac",
    thesisLead:
      "What could a creator-sized audience be worth to a product you own? Start with the simulator and put in your own numbers.",
    focusCallout: "The simulator's conversion rate is your assumption. This archive does not measure sales.",
  },
  vcs: {
    label: "Investors",
    short: "Investors",
    defaultLabTab: "flywheel",
    thesisLead:
      "How the channel moved from sponsorships toward brands it owns, era by era.",
    focusCallout: "Own-brand mentions are counted from titles, transcripts and descriptions. Revenue is not.",
  },
  operators: {
    label: "Marketers",
    short: "Marketers",
    defaultLabTab: "hooks",
    thesisLead:
      "Where brand mentions sit inside a video, and how those videos performed against their neighbours.",
    focusCallout: "These are comparisons, not experiments. Placement was never randomly assigned.",
  },
};

interface AppContextValue {
  lens: PersonaLens;
  setLens: (next: PersonaLens) => void;
  drawerVideoId: string | null;
  drawerTargetSec: number;
  openDrawer: (videoId: string, targetSec?: number) => void;
  closeDrawer: () => void;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();

  // Read ?lens= after the first render, so every page can be prerendered as plain HTML
  // (useSearchParams would make the static build render only a loading message).
  const [lens, setLensState] = useState<PersonaLens>("founders");
  useEffect(() => {
    const raw = new URLSearchParams(window.location.search).get("lens");
    if (raw === "vcs" || raw === "operators" || raw === "founders") setLensState(raw);
  }, [pathname]);

  const [drawerVideoId, setDrawerVideoId] = useState<string | null>(null);
  const [drawerTargetSec, setDrawerTargetSec] = useState<number>(0);

  const setLens = useCallback(
    (next: PersonaLens) => {
      setLensState(next);
      const params = new URLSearchParams(window.location.search);
      params.set("lens", next);
      router.replace(`${pathname}?${params.toString()}`, { scroll: false });
    },
    [pathname, router]
  );

  const openDrawer = useCallback((videoId: string, targetSec = 0) => {
    setDrawerVideoId(videoId);
    setDrawerTargetSec(targetSec);
  }, []);

  const closeDrawer = useCallback(() => {
    setDrawerVideoId(null);
    setDrawerTargetSec(0);
  }, []);

  return (
    <AppContext.Provider
      value={{ lens, setLens, drawerVideoId, drawerTargetSec, openDrawer, closeDrawer }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useAppContext(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) {
    throw new Error("useAppContext must be used inside AppProvider");
  }
  return ctx;
}

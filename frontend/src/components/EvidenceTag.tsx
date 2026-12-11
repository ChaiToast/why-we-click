export type EvidenceLevel = "measured" | "pattern" | "hypothesis";

const STYLES: Record<EvidenceLevel, { label: string; className: string; meaning: string }> = {
  measured: {
    label: "Measured",
    className: "bg-ink text-white border-ink",
    meaning: "Counted from the archive.",
  },
  pattern: {
    label: "Pattern",
    className: "bg-gold text-ink border-gold",
    meaning: "A gap in the data. Chance or something else could explain it.",
  },
  hypothesis: {
    label: "Hypothesis",
    className: "bg-white text-stage border-stage border-dashed",
    meaning: "A psychological explanation that this project has not tested.",
  },
};

export function EvidenceTag({ level }: { level: EvidenceLevel }) {
  const s = STYLES[level];
  return (
    <span
      title={s.meaning}
      className={`inline-block rounded-full border px-2.5 py-0.5 text-sm font-semibold ${s.className}`}
    >
      {s.label}
    </span>
  );
}

export function EvidenceKey() {
  return (
    <dl className="grid gap-3 sm:grid-cols-3">
      {(Object.keys(STYLES) as EvidenceLevel[]).map((level) => (
        <div key={level} className="space-y-1">
          <dt>
            <EvidenceTag level={level} />
          </dt>
          <dd className="text-sm text-inkMuted">{STYLES[level].meaning}</dd>
        </div>
      ))}
    </dl>
  );
}

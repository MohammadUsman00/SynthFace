import { useSynthFaceStore } from "@/store/useSynthFaceStore";

const STAGE_ORDER = ["landmark_detect", "fomm", "wav2lip", "bg_remove", "compose"] as const;

const LABELS = [
  "Landmark detection",
  "FOMM synthesis",
  "Wav2Lip rendering",
  "BG replacement",
  "Video composition",
];

function computeRowPct(
  rowIndex: number,
  stage: string,
  progress: number,
  status: string | null | undefined,
): { pct: number; cls: "done" | "active" | "idle" } {
  const finished = status === "completed" || stage === "done";
  const ix = stage === "queued" ? -1 : STAGE_ORDER.indexOf(stage as (typeof STAGE_ORDER)[number]);

  if (finished) {
    return { pct: 100, cls: "done" };
  }
  if (ix < 0) {
    return { pct: 0, cls: "idle" };
  }
  if (rowIndex < ix) {
    return { pct: 100, cls: "done" };
  }
  if (rowIndex === ix) {
    const p = Math.min(100, Math.max(0, progress | 0));
    return { pct: p, cls: p >= 100 ? "done" : "active" };
  }
  return { pct: 0, cls: "idle" };
}

export function ProcessingProgress() {
  const stage = useSynthFaceStore((s) => String(s.jobStage));
  const progress = useSynthFaceStore((s) => s.jobProgress);
  const status = useSynthFaceStore((s) => s.jobStatus);
  const error = useSynthFaceStore((s) => s.jobError);

  return (
    <div className="prog-stages">
      {LABELS.map((label, i) => {
        const { pct, cls } = computeRowPct(i, stage, progress, status);
        return (
          <div key={label} className="prog-stage">
            <div className="ps-row">
              <span className="ps-name">{label}</span>
              <span className="ps-pct">{Math.round(pct)}%</span>
            </div>
            <div className="ps-track">
              <div className={`ps-fill ${cls}`} style={{ width: `${pct}%` }} />
            </div>
          </div>
        );
      })}
      {error ? (
        <p style={{ fontSize: 11, color: "var(--red)", marginTop: 8 }}>{error}</p>
      ) : null}
    </div>
  );
}

import { useCallback, useEffect, useRef, useState } from "react";
import { useSynthFaceStore } from "@/store/useSynthFaceStore";

export function Timeline() {
  const playhead = useSynthFaceStore((s) => s.timelinePlayhead);
  const setPlayhead = useSynthFaceStore((s) => s.setTimelinePlayhead);
  const tracksRef = useRef<HTMLDivElement>(null);
  const [drag, setDrag] = useState(false);

  const seek = useCallback(
    (clientX: number) => {
      const el = tracksRef.current;
      if (!el) return;
      const rect = el.getBoundingClientRect();
      const x = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
      setPlayhead(x);
    },
    [setPlayhead],
  );

  useEffect(() => {
    if (!drag) return;
    const move = (e: MouseEvent) => seek(e.clientX);
    const up = () => setDrag(false);
    window.addEventListener("mousemove", move);
    window.addEventListener("mouseup", up);
    return () => {
      window.removeEventListener("mousemove", move);
      window.removeEventListener("mouseup", up);
    };
  }, [drag, seek]);

  return (
    <div className="timeline-card">
      <div className="tl-header">
        <span className="tl-title">Timeline</span>
        <div className="tl-tools">
          <button type="button" className="tl-btn">
            ⊞ Snap
          </button>
          <button type="button" className="tl-btn">
            + / −
          </button>
          <button type="button" className="tl-btn">
            ⟲ Reset
          </button>
        </div>
      </div>
      <div className="timeline-body">
        <div className="tl-ruler">
          {["0s", "2s", "4s", "6s", "8s", "10s", "12s"].map((t) => (
            <div key={t} className="tl-ruler-mark">
              {t}
            </div>
          ))}
        </div>
        <div
          ref={tracksRef}
          className="tl-tracks"
          onMouseDown={(e) => {
            setDrag(true);
            seek(e.clientX);
          }}
          role="presentation"
        >
          <div className="tl-track-row">
            <span className="tl-track-name">Video</span>
            <div className="tl-track-lane">
              <div className="tl-segment tl-seg-video">FOMM frames</div>
              <div className="tl-playhead" style={{ left: `${playhead * 100}%` }} />
            </div>
          </div>
          <div className="tl-track-row">
            <span className="tl-track-name">Audio</span>
            <div className="tl-track-lane">
              <div className="tl-segment tl-seg-audio">input audio</div>
            </div>
          </div>
          <div className="tl-track-row">
            <span className="tl-track-name">LipSync</span>
            <div className="tl-track-lane">
              <div className="tl-segment tl-seg-lip">wav2lip output</div>
            </div>
          </div>
          <div className="tl-track-row">
            <span className="tl-track-name">BG</span>
            <div className="tl-track-lane">
              <div className="tl-segment tl-seg-bg">background layer</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

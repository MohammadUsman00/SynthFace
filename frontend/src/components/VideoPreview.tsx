import { useEffect, useRef, useState } from "react";
import { useSynthFaceStore } from "@/store/useSynthFaceStore";

const overlays = ["Landmarks", "Wireframe", "Flow", "Depth"] as const;

export function VideoPreview() {
  const ref = useRef<HTMLVideoElement>(null);
  const url = useSynthFaceStore((s) => s.resultVideoUrl);
  const photoPreviewUrl = useSynthFaceStore((s) => s.photoPreviewUrl);
  const playhead = useSynthFaceStore((s) => s.timelinePlayhead);
  const emotion = useSynthFaceStore((s) => s.emotion);
  const yaw = useSynthFaceStore((s) => s.yaw);
  const pitch = useSynthFaceStore((s) => s.pitch);
  const resolution = useSynthFaceStore((s) => s.resolution);
  const fps = useSynthFaceStore((s) => s.fps);
  const jobStage = useSynthFaceStore((s) => s.jobStage);
  const model = useSynthFaceStore((s) => s.model);
  const [activeOv, setActiveOv] = useState<(typeof overlays)[number]>("Landmarks");

  useEffect(() => {
    const v = ref.current;
    if (!v || !url) return;
    const seek = () => {
      if (v.duration > 0) v.currentTime = playhead * v.duration;
    };
    v.addEventListener("loadedmetadata", seek);
    seek();
    return () => v.removeEventListener("loadedmetadata", seek);
  }, [playhead, url]);

  useEffect(() => {
    const v = ref.current;
    if (!v || !url) return;
    void v.play().catch(() => {});
  }, [url]);

  const frameTotal = 300;
  const frameCur = Math.max(1, Math.round(playhead * frameTotal));

  return (
    <div className="viewport-card">
      <div className="viewport-header">
        <div className="vh-left">
          <div className="vh-dot" />
          <div className="vh-label">
            PREVIEW — {resolution} · {fps}fps
            {jobStage && jobStage !== "queued" ? ` · ${jobStage}` : ""}
          </div>
        </div>
        <div className="vh-model-tag">
          {model === "wav2lip_only"
            ? "Wav2Lip only"
            : model === "sadtalker"
              ? "SadTalker"
              : "FOMM + Wav2Lip"}
        </div>
      </div>
      <div className="viewport-screen" id="viewportScreen">
        {url ? (
          <video
            ref={ref}
            id="previewVideo"
            src={url}
            playsInline
            muted
            loop
            style={{
              display: "block",
              position: "absolute",
              inset: 0,
              width: "100%",
              height: "100%",
              objectFit: "contain",
              zIndex: 6,
              background: "#030508",
            }}
          />
        ) : photoPreviewUrl ? (
          <img
            src={photoPreviewUrl}
            alt=""
            id="previewSourcePhoto"
            style={{
              display: "block",
              position: "absolute",
              inset: 0,
              width: "100%",
              height: "100%",
              objectFit: "contain",
              zIndex: 6,
              background: "#030508",
            }}
          />
        ) : null}
        <div className="vs-grid" />
        <div className="vs-crosshair">
          <div className="vs-crosshair-h" />
          <div className="vs-crosshair-v" />
        </div>
        <div className="vs-corner vs-corner-tl" />
        <div className="vs-corner vs-corner-tr" />
        <div className="vs-corner vs-corner-bl" />
        <div className="vs-corner vs-corner-br" />
        {!url && !photoPreviewUrl ? (
          <div className="vs-face-container">
            <div className="vs-face">
              <div className="vs-face-ring" />
              <div className="vs-face-ring" />
              <div className="vs-face-ring" />
              👤
              <div className="vs-mouth-bar" />
            </div>
          </div>
        ) : null}
        <div className="vs-info">
          <div className="vs-info-chip">
            frame {frameCur}/{frameTotal}
          </div>
          <div className="vs-info-chip">
            yaw: {yaw}° pitch: {pitch}°
          </div>
          <div className="vs-info-chip">emotion: {emotion}</div>
        </div>
        <div className="vs-overlay-controls">
          {overlays.map((label) => (
            <button
              key={label}
              type="button"
              className={`vs-ov-btn${activeOv === label ? " active" : ""}`}
              onClick={() => setActiveOv(label)}
            >
              {label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

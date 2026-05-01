import { useState } from "react";
import { api } from "@/lib/api";
import type { BgMode } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useSynthFaceStore } from "@/store/useSynthFaceStore";

const TABS: { id: BgMode; label: string }[] = [
  { id: "remove", label: "Remove" },
  { id: "blur", label: "Blur" },
  { id: "custom", label: "Custom" },
  { id: "keep", label: "Keep" },
];

export function BackgroundControl() {
  const mode = useSynthFaceStore((s) => s.bgMode);
  const setBgMode = useSynthFaceStore((s) => s.setBgMode);
  const setCustomBg = useSynthFaceStore((s) => s.setCustomBg);
  const [zoneActive, setZoneActive] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const onDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    setZoneActive(false);
    const f = e.dataTransfer.files[0];
    if (!f) return;
    const fd = new FormData();
    fd.append("file", f);
    try {
      const { data } = await api.post<{ file_id: string; path: string }>("/api/upload/background", fd);
      setCustomBg(data.file_id, data.path);
      setErr(null);
    } catch (error: unknown) {
      const msg = error instanceof Error ? error.message : "Background upload failed";
      setErr(msg);
    }
  };

  return (
    <>
      <div className="bg-tabs">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            className={cn("bg-tab", mode === t.id && "active")}
            onClick={() => setBgMode(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>
      <div
        className={cn("upload-zone", zoneActive && "active")}
        id="bgZone"
        style={{ padding: 12 }}
        onClick={() => document.getElementById("sf-bg-file")?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setZoneActive(true);
        }}
        onDragLeave={() => setZoneActive(false)}
        onDrop={onDrop}
      >
        <div className="uz-text">
          <strong>Drop background</strong>
          <span>Image or video file</span>
        </div>
      </div>
      <input
        id="sf-bg-file"
        type="file"
        accept=".jpg,.jpeg,.png,.webp,.mp4,.webm,.mov,video/*,image/*"
        style={{ position: "absolute", width: 0, height: 0, opacity: 0, pointerEvents: "none" }}
        tabIndex={-1}
        aria-hidden
        onChange={async (e) => {
          const f = e.target.files?.[0];
          if (!f) return;
          const fd = new FormData();
          fd.append("file", f);
          try {
            const { data } = await api.post<{ file_id: string; path: string }>("/api/upload/background", fd);
            setCustomBg(data.file_id, data.path);
            setErr(null);
          } catch (error: unknown) {
            const msg = error instanceof Error ? error.message : "Background upload failed";
            setErr(msg);
            return;
          }
          setBgMode("custom");
        }}
      />
      {err ? (
        <div style={{ marginTop: 8, fontSize: 12, color: "#fca5a5" }}>
          {err}
        </div>
      ) : null}
    </>
  );
}

import { useRef, useState } from "react";
import type { AxiosError } from "axios";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useSynthFaceStore } from "@/store/useSynthFaceStore";

export function PhotoUpload() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [zoneActive, setZoneActive] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const setPhoto = useSynthFaceStore((s) => s.setPhoto);
  const preview = useSynthFaceStore((s) => s.photoPreviewUrl);
  const landmarks = useSynthFaceStore((s) => s.landmarks);

  const upload = async (file: File) => {
    const prev = useSynthFaceStore.getState().photoPreviewUrl;
    const fd = new FormData();
    fd.append("file", file);
    fd.append("dense", "true");
    const { data } = await api.post<{
      file_id: string;
      path: string;
      face_crop_path?: string | null;
      landmarks: { x: number; y: number }[];
      landmarks_full?: { x: number; y: number }[];
    }>("/api/upload/photo", fd);
    const pts = data.landmarks_full?.length ? data.landmarks_full : data.landmarks;
    const url = URL.createObjectURL(file);
    if (prev?.startsWith("blob:")) URL.revokeObjectURL(prev);
    setPhoto(data.file_id, data.path, url, pts, Boolean(data.landmarks_full?.length), data.face_crop_path ?? null);
    setErr(null);
  };

  const onPick = (file: File) => {
    void upload(file).catch((e: unknown) => {
      const err = e as AxiosError<{ detail?: string }> | Error;
      const msg =
        (typeof (err as AxiosError<{ detail?: string }>).response?.data?.detail === "string" &&
          (err as AxiosError<{ detail?: string }>).response?.data?.detail) ||
        (err instanceof Error ? err.message : "Photo upload failed");
      setErr(msg);
    });
  };

  return (
    <>
      <div
        role="button"
        tabIndex={0}
        className={cn("upload-zone", zoneActive && "active")}
        onClick={() => inputRef.current?.click()}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            inputRef.current?.click();
          }
        }}
        onDragOver={(e) => {
          e.preventDefault();
          setZoneActive(true);
        }}
        onDragLeave={() => setZoneActive(false)}
        onDrop={(e) => {
          e.preventDefault();
          setZoneActive(false);
          const f = e.dataTransfer.files?.[0];
          if (f) onPick(f);
        }}
      >
        <div className="uz-icon">📂</div>
        <div className="uz-text">
          <strong>Drop photo here</strong>
          <span>JPG · PNG · WEBP · JFIF · max 10MB</span>
        </div>
      </div>
      <input
        ref={inputRef}
        type="file"
        accept=".jpg,.jpeg,.jfif,.png,.webp,image/*"
        style={{ position: "absolute", width: 0, height: 0, opacity: 0, pointerEvents: "none" }}
        tabIndex={-1}
        aria-hidden
        onChange={(e) => {
          const f = e.target.files?.[0];
          const el = e.target;
          if (f) onPick(f);
          el.value = "";
        }}
      />

      <div className="face-preview-box" id="facePreviewBox">
        {preview ? (
          <img
            src={preview}
            alt=""
            style={{ display: "block", position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "contain", zIndex: 1 }}
          />
        ) : null}
        <div
          id="landmarkLayer"
          style={{ position: "absolute", inset: 0, pointerEvents: "none", zIndex: 2 }}
        >
          {landmarks.map((lm, i) => (
            <div
              key={i}
              className="fpb-dot"
              style={{
                left: `${lm.x * 100}%`,
                top: `${lm.y * 100}%`,
                transform: "translate(-50%, -50%)",
              }}
            />
          ))}
        </div>
        <div className="fpb-face" id="fpbFacePlaceholder" style={{ display: preview ? "none" : "flex" }}>
          👤
        </div>
        <div className="fpb-tag" id="faceStatusTag">
          {preview
            ? `${landmarks.length}-point mesh (API)`
            : "Face mesh pending"}
        </div>
      </div>
      {err ? (
        <div style={{ marginTop: 8, fontSize: 12, color: "#fca5a5" }}>
          {err}
        </div>
      ) : null}
    </>
  );
}

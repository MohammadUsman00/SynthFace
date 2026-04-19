import { useCallback, useEffect, useRef } from "react";
import { api, GENERATE_ENDPOINT } from "@/lib/api";
import { useSynthFaceStore } from "@/store/useSynthFaceStore";
import { useJobWebSocket } from "./useWebSocket";

export function useGeneration() {
  const jobId = useSynthFaceStore((x) => x.jobId);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useJobWebSocket(jobId);

  useEffect(() => () => {
    if (pollRef.current) clearInterval(pollRef.current);
  }, []);

  const generate = useCallback(async () => {
    const s = useSynthFaceStore.getState();
    if (!s.photoPath || !s.audioPath) {
      throw new Error("Upload a portrait and audio first.");
    }

    s.resetJob();
    const body = {
      photo_path: s.photoPath,
      audio_path: s.audioPath,
      face_crop_path: s.faceCropPath,
      emotion: s.emotion,
      model: s.model,
      bg_mode: s.bgMode,
      yaw: s.yaw,
      pitch: s.pitch,
      roll: s.roll,
      expression_intensity: s.expressionIntensity,
      resolution: s.resolution,
      fps: s.fps,
      export_format: s.exportFormat,
      custom_bg_path: s.bgMode === "custom" && s.customBgPath ? s.customBgPath : null,
    };

    const { data } = await api.post<{ job_id: string }>(GENERATE_ENDPOINT[s.model], body);
    useSynthFaceStore.getState().setJob(data.job_id);
    useSynthFaceStore.getState().setProgress("queued", 0, "queued", null);

    if (pollRef.current) clearInterval(pollRef.current);
    pollRef.current = setInterval(async () => {
      try {
        const st = await api.get<{
          status: string;
          stage: string;
          progress: number;
          estimated_seconds_remaining?: number | null;
          error?: string | null;
        }>(`/api/job/${data.job_id}/status`);
        const z = useSynthFaceStore.getState();
        z.setProgress(st.data.stage, st.data.progress, st.data.status, st.data.error ?? null);
        if (st.data.estimated_seconds_remaining != null) {
          z.setEst(st.data.estimated_seconds_remaining);
        }
        if (st.data.status === "completed") {
          const base = import.meta.env.VITE_API_BASE ?? "";
          z.setResultUrl(`${base}/api/result/${data.job_id}?t=${Date.now()}`);
          if (pollRef.current) clearInterval(pollRef.current);
        }
        if (st.data.status === "failed") {
          if (pollRef.current) clearInterval(pollRef.current);
        }
      } catch {
        if (pollRef.current) clearInterval(pollRef.current);
      }
    }, 800);
  }, []);

  return { generate };
}

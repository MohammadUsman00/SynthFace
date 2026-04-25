import { useCallback, useEffect, useRef } from "react";
import { api, GENERATE_ENDPOINT } from "@/lib/api";
import { useSynthFaceStore } from "@/store/useSynthFaceStore";
import { useJobWebSocket } from "./useWebSocket";

export function useGeneration() {
  const jobId = useSynthFaceStore((x) => x.jobId);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const wsDownRef = useRef(false);

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }, []);

  const startPolling = useCallback((id: string) => {
    stopPolling();
    pollRef.current = setInterval(async () => {
      try {
        const st = await api.get<{
          status: string;
          stage: string;
          progress: number;
          estimated_seconds_remaining?: number | null;
          error?: string | null;
        }>(`/api/job/${id}/status`);
        const z = useSynthFaceStore.getState();
        z.setProgress(st.data.stage, st.data.progress, st.data.status, st.data.error ?? null);
        if (st.data.estimated_seconds_remaining != null) {
          z.setEst(st.data.estimated_seconds_remaining);
        }
        if (st.data.status === "completed") {
          const base = import.meta.env.VITE_API_BASE ?? "";
          z.setResultUrl(`${base}/api/result/${id}?t=${Date.now()}`);
          stopPolling();
        }
        if (st.data.status === "failed") {
          stopPolling();
        }
      } catch {
        stopPolling();
      }
    }, 800);
  }, [stopPolling]);

  useJobWebSocket(jobId, () => {
    if (!jobId) return;
    if (wsDownRef.current) return;
    wsDownRef.current = true;
    startPolling(jobId);
  });

  useEffect(() => () => {
    stopPolling();
  }, [stopPolling]);

  const generate = useCallback(async () => {
    const s = useSynthFaceStore.getState();
    if (!s.photoId || !s.audioId) {
      throw new Error("Upload a portrait and audio first.");
    }

    wsDownRef.current = false;
    s.resetJob();
    const body = {
      photo_id: s.photoId,
      audio_id: s.audioId,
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
      background_id: s.bgMode === "custom" ? s.customBgId : null,
    };

    const { data } = await api.post<{ job_id: string }>(GENERATE_ENDPOINT[s.model], body);
    useSynthFaceStore.getState().setJob(data.job_id);
    useSynthFaceStore.getState().setProgress("queued", 0, "queued", null);
    // Polling is fallback only; WS path handles normal updates.
    setTimeout(() => {
      if (wsDownRef.current) startPolling(data.job_id);
    }, 3500);
  }, [startPolling]);

  return { generate };
}

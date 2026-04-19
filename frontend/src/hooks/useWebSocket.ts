import { useEffect, useRef } from "react";
import { useSynthFaceStore } from "@/store/useSynthFaceStore";

export function useJobWebSocket(jobId: string | null) {
  const wsRef = useRef<WebSocket | null>(null);
  const setProgress = useSynthFaceStore((s) => s.setProgress);
  const setResultUrl = useSynthFaceStore((s) => s.setResultUrl);

  useEffect(() => {
    if (!jobId) return;

    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const host = window.location.host;
    const url = `${proto}//${host}/ws/${jobId}`;

    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data as string) as {
          stage?: string;
          progress?: number;
          status?: string;
          error?: string | null;
        };
        setProgress(
          data.stage ?? "",
          Number(data.progress) || 0,
          data.status ?? null,
          data.error ?? null,
        );
        if (data.status === "completed") {
          const base = import.meta.env.VITE_API_BASE ?? "";
          setResultUrl(`${base}/api/result/${jobId}?t=${Date.now()}`);
        }
        if (data.status === "failed") {
          setResultUrl(null);
        }
      } catch {
        /* ignore */
      }
    };

    ws.onerror = () => {
      setProgress("error", 0, "failed", "WebSocket error");
    };

    return () => {
      ws.close();
      wsRef.current = null;
    };
  }, [jobId, setProgress, setResultUrl]);
}

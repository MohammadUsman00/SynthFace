import { useEffect, useRef } from "react";
import { useSynthFaceStore } from "@/store/useSynthFaceStore";

function buildWsUrl(jobId: string): string {
  const base = import.meta.env.VITE_API_BASE?.trim();
  const apiKey = import.meta.env.VITE_API_KEY?.trim();
  if (base) {
    const u = new URL(base, window.location.origin);
    u.protocol = u.protocol === "https:" ? "wss:" : "ws:";
    u.pathname = `/ws/${jobId}`;
    u.search = "";
    if (apiKey) u.searchParams.set("api_key", apiKey);
    return u.toString();
  }
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  const u = new URL(`${proto}//${window.location.host}/ws/${jobId}`);
  if (apiKey) u.searchParams.set("api_key", apiKey);
  return u.toString();
}

export function useJobWebSocket(jobId: string | null, onDisconnected?: () => void) {
  const wsRef = useRef<WebSocket | null>(null);
  const setProgress = useSynthFaceStore((s) => s.setProgress);
  const setResultUrl = useSynthFaceStore((s) => s.setResultUrl);

  useEffect(() => {
    if (!jobId) return;

    const url = buildWsUrl(jobId);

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
      onDisconnected?.();
    };
    ws.onclose = () => onDisconnected?.();

    return () => {
      ws.close();
      wsRef.current = null;
    };
  }, [jobId, onDisconnected, setProgress, setResultUrl]);
}

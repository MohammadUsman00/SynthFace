import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useSynthFaceStore } from "@/store/useSynthFaceStore";

function formatTime(s: number) {
  const t = Math.max(0, s || 0);
  const m = Math.floor(t / 60);
  const sec = Math.floor(t % 60);
  return `${m}:${sec < 10 ? "0" : ""}${sec}`;
}

function WaveformBars({ peaks, accent, count }: { peaks: number[]; accent: string; count: number }) {
  const fallback = useMemo(
    () =>
      Array.from({ length: count }, (_, i) => {
        const played = i < Math.floor(count * 0.35);
        const h = Math.round(6 + Math.abs(Math.sin(i * 0.47)) * 30 + ((i * 17) % 13));
        return { h, played };
      }),
    [count],
  );

  return (
    <div className="waveform-bars" id="studioWave">
      {Array.from({ length: count }, (_, i) => {
        if (peaks?.length) {
          const pk = peaks[Math.floor((i * peaks.length) / count)] ?? 0.3;
          const h = Math.round(6 + pk * 34);
          return (
            <div
              key={i}
              className="wb"
              style={{
                height: `${h}px`,
                background: accent,
                opacity: 0.85,
              }}
            />
          );
        }
        const { h, played } = fallback[i]!;
        return (
          <div
            key={i}
            className="wb"
            style={{
              height: `${h}px`,
              background: played ? accent : "rgba(139,156,200,0.2)",
              opacity: played ? 1 : 0.5,
              animation: played
                ? `wave ${(0.8 + (i % 7) * 0.1).toFixed(2)}s ease-in-out ${((i % 5) * 0.1).toFixed(2)}s infinite`
                : undefined,
            }}
          />
        );
      })}
    </div>
  );
}

export function AudioUpload() {
  const [zoneActive, setZoneActive] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [blobUrl, setBlobUrl] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const [pos, setPos] = useState(0);
  const rafRef = useRef<number>(0);
  const [recState, setRecState] = useState<"idle" | "recording">("idle");
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  const setAudio = useSynthFaceStore((s) => s.setAudio);
  const audioDuration = useSynthFaceStore((s) => s.audioDuration);
  const peaks = useSynthFaceStore((s) => s.waveformPeaks);

  const processFile = async (file: File) => {
    const url = URL.createObjectURL(file);
    setBlobUrl((old) => {
      if (old) URL.revokeObjectURL(old);
      return url;
    });
    const fd = new FormData();
    fd.append("file", file, file.name);
    const { data } = await api.post<{
      file_id: string;
      path: string;
      duration_sec: number;
      waveform_peaks: number[];
    }>("/api/upload/audio", fd);
    setAudio(data.file_id, data.path, data.duration_sec, data.waveform_peaks);
    setErr(null);
  };

  useEffect(() => {
    if (!blobUrl) return;
    const a = new Audio(blobUrl);
    audioRef.current = a;
    return () => {
      a.pause();
      audioRef.current = null;
    };
  }, [blobUrl]);

  useEffect(() => {
    const tick = () => {
      const a = audioRef.current;
      if (a && !a.paused) setPos(a.currentTime || 0);
      rafRef.current = requestAnimationFrame(tick);
    };
    rafRef.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafRef.current);
  }, []);

  const togglePlay = () => {
    const a = audioRef.current;
    if (!a) return;
    if (a.paused) void a.play();
    else a.pause();
  };

  const displayDur = audioDuration || audioRef.current?.duration || 0;

  const onSeek = (e: React.MouseEvent<HTMLDivElement>) => {
    const a = audioRef.current;
    if (!a || !displayDur) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width;
    a.currentTime = x * displayDur;
    setPos(a.currentTime);
  };

  const startRecord = async () => {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    chunksRef.current = [];
    const mr = new MediaRecorder(stream);
    mediaRecorderRef.current = mr;
    mr.ondataavailable = (ev) => {
      if (ev.data.size) chunksRef.current.push(ev.data);
    };
    mr.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      const blob = new Blob(chunksRef.current, { type: "audio/webm" });
      const f = new File([blob], "recording.webm", { type: blob.type });
      try {
        await processFile(f);
      } catch (error: unknown) {
        const msg = error instanceof Error ? error.message : "Recorded audio upload failed";
        setErr(msg);
      } finally {
        setRecState("idle");
      }
    };
    mr.start();
    setRecState("recording");
  };

  const stopRecord = () => {
    mediaRecorderRef.current?.stop();
  };

  return (
    <>
      <div
        role="button"
        tabIndex={0}
        className={cn("upload-zone", zoneActive && "active")}
        id="audioZone"
        onClick={() => document.getElementById("sf-audio-file")?.click()}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            document.getElementById("sf-audio-file")?.click();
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
          if (f) {
            void processFile(f).catch((error: unknown) => {
              const msg = error instanceof Error ? error.message : "Audio upload failed";
              setErr(msg);
            });
          }
        }}
      >
        <div className="uz-icon">🎵</div>
        <div className="uz-text">
          <strong>Drop audio or record</strong>
          <span>MP3 · WAV · OGG · M4A</span>
        </div>
      </div>
      <div style={{ display: "flex", gap: 8, marginBottom: 8 }}>
        <button
          type="button"
          className="bg-tab"
          style={{ flex: "none", padding: "6px 12px" }}
          onClick={(e) => {
            e.stopPropagation();
            if (recState === "recording") {
              stopRecord();
              return;
            }
            void startRecord().catch((error: unknown) => {
              const msg = error instanceof Error ? error.message : "Microphone access failed";
              setErr(msg);
              setRecState("idle");
            });
          }}
        >
          {recState === "recording" ? "Stop recording" : "Record mic"}
        </button>
      </div>
      {err ? (
        <div style={{ marginBottom: 8, fontSize: 12, color: "#fca5a5" }}>
          {err}
        </div>
      ) : null}
      <input
        id="sf-audio-file"
        type="file"
        accept=".mp3,.wav,.ogg,.m4a,audio/*"
        style={{ position: "absolute", width: 0, height: 0, opacity: 0, pointerEvents: "none" }}
        tabIndex={-1}
        aria-hidden
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) {
            void processFile(f).catch((error: unknown) => {
              const msg = error instanceof Error ? error.message : "Audio upload failed";
              setErr(msg);
            });
          }
        }}
      />

      <div className="waveform-box">
        <WaveformBars peaks={peaks} accent="var(--accent)" count={50} />
        <div className="audio-controls">
          <button type="button" className="play-btn" id="playAudioBtn" onClick={togglePlay}>
            <div className="play-triangle" />
          </button>
          <div className="progress-track" id="audioProgressTrack" onClick={onSeek} role="presentation">
            <div
              className="progress-thumb"
              id="audioProgressThumb"
              style={{
                width: `${displayDur ? Math.min(100, (pos / displayDur) * 100) : 35}%`,
              }}
            />
          </div>
          <span className="time-tag" id="audioTimeTag">
            {formatTime(pos)} / {formatTime(displayDur)}
          </span>
        </div>
      </div>
    </>
  );
}

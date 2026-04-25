import { create } from "zustand";
import type { BgMode, ModelId } from "@/lib/api";

export type ProgressStage =
  | "queued"
  | "landmark_detect"
  | "fomm"
  | "wav2lip"
  | "bg_remove"
  | "compose"
  | "done"
  | "error";

interface State {
  photoId: string | null;
  photoPath: string | null;
  /** Server path to aligned face crop from photo upload (optional). */
  faceCropPath: string | null;
  photoPreviewUrl: string | null;
  landmarks: { x: number; y: number }[];
  landmarksDense: boolean;
  audioId: string | null;
  audioPath: string | null;
  audioDuration: number;
  waveformPeaks: number[];
  customBgId: string | null;
  customBgPath: string | null;

  emotion: string;
  yaw: number;
  pitch: number;
  roll: number;
  expressionIntensity: number;
  bgMode: BgMode;
  model: ModelId;
  resolution: "480p" | "720p" | "1080p";
  fps: number;
  exportFormat: "mp4" | "webm" | "gif";

  jobId: string | null;
  jobStatus: string | null;
  jobStage: ProgressStage | string;
  jobProgress: number;
  jobError: string | null;
  estSeconds: number | null;
  resultVideoUrl: string | null;

  timelinePlayhead: number;
  setTimelinePlayhead: (v: number) => void;

  setPhoto: (
    fileId: string,
    path: string,
    preview: string,
    landmarks: { x: number; y: number }[],
    dense?: boolean,
    faceCropPath?: string | null,
  ) => void;
  setAudio: (fileId: string, path: string, duration: number, peaks: number[]) => void;
  setCustomBg: (fileId: string | null, path: string | null) => void;
  setEmotion: (e: string) => void;
  setPose: (yaw: number, pitch: number, roll: number) => void;
  setIntensity: (n: number) => void;
  setBgMode: (m: BgMode) => void;
  setModel: (m: ModelId) => void;
  setExport: (res: State["resolution"], fps: number, fmt: State["exportFormat"]) => void;
  setJob: (id: string | null) => void;
  setProgress: (stage: string, progress: number, status: string | null | undefined, err: string | null | undefined) => void;
  setResultUrl: (url: string | null) => void;
  setEst: (n: number | null) => void;
  resetJob: () => void;
}

export const useSynthFaceStore = create<State>((set) => ({
  photoId: null,
  photoPath: null,
  faceCropPath: null,
  photoPreviewUrl: null,
  landmarks: [],
  landmarksDense: false,
  audioId: null,
  audioPath: null,
  audioDuration: 0,
  waveformPeaks: [],
  customBgId: null,
  customBgPath: null,

  emotion: "neutral",
  yaw: 0,
  pitch: 0,
  roll: 0,
  expressionIntensity: 65,
  bgMode: "remove",
  model: "fomm_wav2lip",
  resolution: "720p",
  fps: 25,
  exportFormat: "mp4",

  jobId: null,
  jobStatus: null,
  jobStage: "queued",
  jobProgress: 0,
  jobError: null,
  estSeconds: null,
  resultVideoUrl: null,

  timelinePlayhead: 0.35,

  setTimelinePlayhead: (v) => set({ timelinePlayhead: Math.max(0, Math.min(1, v)) }),

  setPhoto: (fileId, path, preview, landmarks, dense = false, faceCropPath) =>
    set({
      photoId: fileId,
      photoPath: path,
      photoPreviewUrl: preview,
      landmarks,
      landmarksDense: dense,
      faceCropPath: faceCropPath ?? null,
      // New source image replaces any prior run in the main viewport.
      jobId: null,
      jobStatus: null,
      jobStage: "queued",
      jobProgress: 0,
      jobError: null,
      estSeconds: null,
      resultVideoUrl: null,
    }),

  setAudio: (fileId, path, duration, peaks) =>
    set({ audioId: fileId, audioPath: path, audioDuration: duration, waveformPeaks: peaks }),

  setCustomBg: (fileId, path) => set({ customBgId: fileId, customBgPath: path }),

  setEmotion: (emotion) => set({ emotion }),
  setPose: (yaw, pitch, roll) => set({ yaw, pitch, roll }),
  setIntensity: (expressionIntensity) => set({ expressionIntensity }),
  setBgMode: (bgMode) => set({ bgMode }),
  setModel: (model) => set({ model }),
  setExport: (resolution, fps, exportFormat) => set({ resolution, fps, exportFormat }),

  setJob: (jobId) => set({ jobId }),
  setProgress: (jobStage, jobProgress, jobStatus, jobError) =>
    set({
      jobStage,
      jobProgress,
      jobStatus: jobStatus === undefined ? null : jobStatus,
      jobError: jobError === undefined ? null : jobError,
    }),
  setResultUrl: (resultVideoUrl) => set({ resultVideoUrl }),
  setEst: (estSeconds) => set({ estSeconds }),

  resetJob: () =>
    set({
      jobId: null,
      jobStatus: null,
      jobStage: "queued",
      jobProgress: 0,
      jobError: null,
      estSeconds: null,
      resultVideoUrl: null,
    }),
}));

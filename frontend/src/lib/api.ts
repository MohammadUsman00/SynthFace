import axios from "axios";

/** Same-origin in dev (Vite proxy) or absolute URL in production */
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || "",
});

// Defaulting Content-Type to application/json breaks multipart uploads (422).
// Never set multipart/form-data manually — the boundary is required.
api.interceptors.request.use((config) => {
  const apiKey = import.meta.env.VITE_API_KEY?.trim();
  if (apiKey) {
    config.headers = config.headers ?? {};
    if (typeof config.headers.set === "function") {
      config.headers.set("x-api-key", apiKey);
    } else {
      (config.headers as Record<string, unknown>)["x-api-key"] = apiKey;
    }
  }
  if (config.data instanceof FormData) {
    if (typeof config.headers.delete === "function") {
      config.headers.delete("Content-Type");
    } else {
      delete (config.headers as Record<string, unknown>)["Content-Type"];
    }
  }
  return config;
});

export type ModelId = "fomm_wav2lip" | "wav2lip_only" | "sadtalker";
export type BgMode = "remove" | "blur" | "custom" | "keep";

/** Backend routes that pin `model` server-side; avoids client tampering. */
export const GENERATE_ENDPOINT: Record<ModelId, string> = {
  fomm_wav2lip: "/api/generate/fomm-wav2lip",
  wav2lip_only: "/api/generate/wav2lip-only",
  sadtalker: "/api/generate/sadtalker",
};

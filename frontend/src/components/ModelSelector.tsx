import type { ModelId } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useSynthFaceStore } from "@/store/useSynthFaceStore";

const MODELS: {
  id: ModelId;
  name: string;
  desc: string;
  tags: { text: string; cls: string }[];
}[] = [
  {
    id: "fomm_wav2lip",
    name: "FOMM + Wav2Lip",
    desc: "Best quality output",
    tags: [
      { text: "High quality", cls: "mt-quality" },
      { text: "Full control", cls: "mt-full" },
    ],
  },
  {
    id: "wav2lip_only",
    name: "Wav2Lip only",
    desc: "Faster inference",
    tags: [{ text: "2× faster", cls: "mt-fast" }],
  },
  {
    id: "sadtalker",
    name: "SadTalker",
    desc: "Full body animation",
    tags: [{ text: "Pose driven", cls: "mt-full" }],
  },
];

export function ModelSelector() {
  const model = useSynthFaceStore((s) => s.model);
  const setModel = useSynthFaceStore((s) => s.setModel);

  return (
    <div className="model-options">
      {MODELS.map((m) => (
        <button
          key={m.id}
          type="button"
          className={cn("model-opt", model === m.id && "active")}
          onClick={() => setModel(m.id)}
        >
          <div className="model-radio">
            <div className="model-radio-dot" />
          </div>
          <div className="model-info">
            <div className="model-name">{m.name}</div>
            <div className="model-desc">{m.desc}</div>
            <div className="model-tags">
              {m.tags.map((t) => (
                <span key={t.text} className={`model-tag ${t.cls}`}>
                  {t.text}
                </span>
              ))}
            </div>
          </div>
        </button>
      ))}
    </div>
  );
}

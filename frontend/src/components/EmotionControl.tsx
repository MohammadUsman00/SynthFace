import { cn } from "@/lib/utils";
import { useSynthFaceStore } from "@/store/useSynthFaceStore";

const EMOTIONS: { id: string; label: string; icon: string }[] = [
  { id: "neutral", label: "Neutral", icon: "😐" },
  { id: "happy", label: "Happy", icon: "😊" },
  { id: "sad", label: "Sad", icon: "😢" },
  { id: "surprised", label: "Surprised", icon: "😲" },
  { id: "angry", label: "Angry", icon: "😠" },
  { id: "fearful", label: "Fearful", icon: "😨" },
];

export function EmotionControl() {
  const emotion = useSynthFaceStore((s) => s.emotion);
  const setEmotion = useSynthFaceStore((s) => s.setEmotion);

  return (
    <div className="emotion-grid">
      {EMOTIONS.map((e) => (
        <button
          key={e.id}
          type="button"
          className={cn("emo-btn", emotion === e.id && "active")}
          onClick={() => setEmotion(e.id)}
        >
          <span className="emo-icon">{e.icon}</span>
          {e.label}
        </button>
      ))}
    </div>
  );
}

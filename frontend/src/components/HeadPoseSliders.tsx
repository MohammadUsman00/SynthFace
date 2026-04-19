import { useSynthFaceStore } from "@/store/useSynthFaceStore";

export function HeadPoseSliders() {
  const yaw = useSynthFaceStore((s) => s.yaw);
  const pitch = useSynthFaceStore((s) => s.pitch);
  const roll = useSynthFaceStore((s) => s.roll);
  const intensity = useSynthFaceStore((s) => s.expressionIntensity);
  const setPose = useSynthFaceStore((s) => s.setPose);
  const setIntensity = useSynthFaceStore((s) => s.setIntensity);

  return (
    <div className="slider-group">
      <div className="slider-item">
        <div className="slider-row-label">
          <span className="slabel">Yaw (left–right)</span>
          <span className="sval" id="yawVal">
            {yaw}°
          </span>
        </div>
        <input
          type="range"
          min={-30}
          max={30}
          value={yaw}
          step={1}
          onChange={(e) => setPose(Number(e.target.value), pitch, roll)}
        />
      </div>
      <div className="slider-item">
        <div className="slider-row-label">
          <span className="slabel">Pitch (up–down)</span>
          <span className="sval" id="pitchVal">
            {pitch}°
          </span>
        </div>
        <input
          type="range"
          min={-20}
          max={20}
          value={pitch}
          step={1}
          onChange={(e) => setPose(yaw, Number(e.target.value), roll)}
        />
      </div>
      <div className="slider-item">
        <div className="slider-row-label">
          <span className="slabel">Roll (tilt)</span>
          <span className="sval" id="rollVal">
            {roll}°
          </span>
        </div>
        <input
          type="range"
          min={-15}
          max={15}
          value={roll}
          step={1}
          onChange={(e) => setPose(yaw, pitch, Number(e.target.value))}
        />
      </div>
      <div className="slider-item">
        <div className="slider-row-label">
          <span className="slabel">Expression intensity</span>
          <span className="sval" id="intensityVal">
            {intensity}%
          </span>
        </div>
        <input
          type="range"
          min={0}
          max={100}
          value={intensity}
          step={1}
          onChange={(e) => setIntensity(Number(e.target.value))}
        />
      </div>
    </div>
  );
}

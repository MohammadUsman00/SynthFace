import { cn } from "@/lib/utils";
import { useSynthFaceStore } from "@/store/useSynthFaceStore";

export function ExportPanel() {
  const resolution = useSynthFaceStore((s) => s.resolution);
  const fps = useSynthFaceStore((s) => s.fps);
  const exportFormat = useSynthFaceStore((s) => s.exportFormat);
  const setExport = useSynthFaceStore((s) => s.setExport);

  return (
    <div className="panel-body">
      <div>
        <div className="field-label">Resolution</div>
        <div className="res-options">
          {(["480p", "720p", "1080p"] as const).map((r) => (
            <button
              key={r}
              type="button"
              className={cn("res-btn", resolution === r && "active")}
              onClick={() => setExport(r, fps, exportFormat)}
            >
              {r}
            </button>
          ))}
        </div>
      </div>
      <div>
        <div className="field-label">Format</div>
        <div className="fmt-options">
          {(["mp4", "webm", "gif"] as const).map((f) => (
            <button
              key={f}
              type="button"
              className={cn("fmt-btn", exportFormat === f && "active")}
              onClick={() => setExport(resolution, fps, f)}
            >
              {f.toUpperCase()}
            </button>
          ))}
        </div>
      </div>
      <div className="slider-item">
        <div className="slider-row-label">
          <span className="slabel">Frame Rate</span>
          <span className="sval" id="fpsVal">
            {fps} fps
          </span>
        </div>
        <input
          type="range"
          min={12}
          max={60}
          value={fps}
          step={1}
          onChange={(e) => setExport(resolution, Number(e.target.value), exportFormat)}
        />
      </div>
    </div>
  );
}

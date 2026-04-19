import { useMemo } from "react";

/** Matches `makeWave('heroWave', 30, '#6c63ff')` in synthface.html */
export function HeroWave() {
  const bars = useMemo(
    () =>
      Array.from({ length: 30 }, (_, i) => {
        const played = i < Math.floor(30 * 0.35);
        const h = Math.round(6 + Math.abs(Math.sin(i * 0.47)) * 30 + ((i * 13) % 12));
        return { i, played, h };
      }),
    [],
  );

  return (
    <div className="vpb-waveform" id="heroWave">
      {bars.map(({ i, played, h }) => (
        <div
          key={i}
          className="vpb-bar"
          style={{
            height: `${h}px`,
            background: played ? "#6c63ff" : "rgba(139,156,200,0.2)",
            opacity: played ? 0.7 : 0.5,
            animation: played
              ? `wave ${(0.8 + (i % 7) * 0.1).toFixed(2)}s ease-in-out ${((i % 5) * 0.1).toFixed(2)}s infinite`
              : undefined,
          }}
        />
      ))}
    </div>
  );
}

export function RiskGauge({ score, verdict }) {
  const circumference = 2 * Math.PI * 54;
  return (
    <div
      className={`gauge ${verdict.toLowerCase()}`}
      role="img"
      aria-label={`Risk score ${score} out of 100, ${verdict}`}
    >
      <svg viewBox="0 0 128 128" aria-hidden="true">
        <circle className="gauge-track" cx="64" cy="64" r="54" />
        <circle
          className="gauge-value"
          cx="64"
          cy="64"
          r="54"
          strokeDasharray={circumference}
          style={{ "--gap": circumference * (1 - score / 100), "--circumference": circumference }}
        />
      </svg>
      <div aria-hidden="true">
        <strong>{score}</strong>
        <span>out of 100</span>
      </div>
    </div>
  );
}

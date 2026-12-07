import React from 'react';

interface ScoreGaugeProps {
  score: number;
  projectedScore?: number;
  fitTier: string;
  size?: number;
}

export const ScoreGauge: React.FC<ScoreGaugeProps> = ({
  score,
  projectedScore,
  fitTier,
  size = 168,
}) => {
  const strokeWidth = 13;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score));
  const offset = circumference - (clamped / 100) * circumference;

  const hasProjection =
    projectedScore !== undefined && projectedScore > clamped + 0.4;
  const projClamped = hasProjection
    ? Math.max(0, Math.min(100, projectedScore!))
    : clamped;
  const projOffset = circumference - (projClamped / 100) * circumference;

  const strokeClass =
    clamped >= 78
      ? 'stroke-emerald-600 dark:stroke-emerald-400'
      : clamped >= 60
      ? 'stroke-neutral-900 dark:stroke-neutral-100'
      : clamped >= 42
      ? 'stroke-amber-600 dark:stroke-amber-400'
      : 'stroke-rose-600 dark:stroke-rose-400';

  const tierColors =
    clamped >= 78
      ? 'border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300'
      : clamped >= 60
      ? 'border-neutral-300 bg-neutral-100 text-neutral-900 dark:border-neutral-700 dark:bg-neutral-800 dark:text-neutral-100'
      : clamped >= 42
      ? 'border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-300'
      : 'border-rose-200 bg-rose-50 text-rose-800 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-300';

  return (
    <div className="flex flex-col items-center">
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            className="stroke-neutral-200 dark:stroke-neutral-800"
            strokeWidth={strokeWidth}
          />
          {hasProjection && (
            <circle
              cx={size / 2}
              cy={size / 2}
              r={radius}
              fill="none"
              className="stroke-emerald-500/35 transition-all duration-500"
              strokeWidth={strokeWidth}
              strokeDasharray={circumference}
              strokeDashoffset={projOffset}
              strokeLinecap="round"
            />
          )}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            className={`${strokeClass} transition-all duration-700 ease-out`}
            strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
          />
        </svg>

        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          <span className="font-mono text-3xl font-bold tracking-tight text-neutral-900 dark:text-white">
            {Math.round(clamped)}%
          </span>
          <span className="text-[11px] font-medium uppercase tracking-wider text-neutral-500 dark:text-neutral-400">
            Match Score
          </span>
          {hasProjection && (
            <span className="mt-0.5 text-[11px] font-semibold text-emerald-700 dark:text-emerald-400">
              → {Math.round(projClamped)}%
            </span>
          )}
        </div>
      </div>

      <span
        className={`mt-3 rounded-full border px-3 py-1 text-xs font-semibold ${tierColors}`}
      >
        {fitTier}
      </span>
    </div>
  );
};

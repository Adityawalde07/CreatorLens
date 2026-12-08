import { TrendingDown, TrendingUp } from "lucide-react";
import { IconTile } from "./Primitives";
import { MetricTooltip } from "./StateViews";

export function StatCard({
  label,
  value,
  subtext,
  deltaPct,
  icon,
  tone = "primary",
  definition,
  guidance,
}) {
  return (
    <div className="card-frosted rounded-card p-5 transition hover:border-primary/30">
      <div className="flex items-start justify-between gap-3">
        <div className="space-y-2">
          <div className="text-xs font-semibold text-ink-2">
            {definition ? (
              <MetricTooltip label={label} definition={definition} guidance={guidance} />
            ) : (
              label
            )}
          </div>
          <p className="font-heading text-2xl font-bold tracking-tight text-ink sm:text-[28px]">
            {value}
          </p>
        </div>
        <IconTile icon={icon} tone={tone} />
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
        {deltaPct !== null && deltaPct !== undefined && (
          <span
            className={`inline-flex items-center gap-1 rounded-badge px-2 py-0.5 font-semibold ${
              deltaPct >= 0
                ? "bg-success-soft text-success"
                : "bg-danger-soft text-danger"
            }`}
          >
            {deltaPct >= 0 ? (
              <TrendingUp className="h-3 w-3" aria-hidden="true" />
            ) : (
              <TrendingDown className="h-3 w-3" aria-hidden="true" />
            )}
            {deltaPct >= 0 ? `+${deltaPct}%` : `${deltaPct}%`}
          </span>
        )}
        {subtext && <span className="text-ink-2">{subtext}</span>}
      </div>
    </div>
  );
}

export function ProgressRing({ score = 0, max = 100, label = "Score", size = 148 }) {
  const clamped = Math.max(0, Math.min(max, Number(score) || 0));
  const compact = size <= 110;
  const strokeWidth = compact ? 9 : 12;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const progress = max > 0 ? clamped / max : 0;
  const dashOffset = circumference * (1 - progress);
  const strokeColor =
    clamped >= 75 ? "var(--success)" : clamped >= 50 ? "var(--primary)" : "var(--warning)";

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="var(--border)"
          strokeWidth={strokeWidth}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={strokeColor}
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
          strokeLinecap="round"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center leading-tight">
        <span className={`font-heading font-extrabold text-ink ${compact ? "text-xl" : "text-3xl"}`}>
          {clamped}
        </span>
        <span className={`font-medium text-ink-2 ${compact ? "text-[10px]" : "text-xs"}`}>
          {compact ? `/${max}` : `/${max} ${label}`}
        </span>
      </div>
    </div>
  );
}

export function ChartCard({ title, subtitle, action, summary, children, className = "" }) {
  return (
    <section className={`card-frosted min-w-0 overflow-hidden rounded-card p-5 sm:p-6 ${className}`}>
      <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="font-heading text-lg font-bold text-ink">{title}</h2>
          {subtitle && <p className="mt-0.5 text-xs text-ink-2">{subtitle}</p>}
        </div>
        {action}
      </div>
      {children}
      {summary && <p className="mt-3 text-xs text-ink-2">{summary}</p>}
    </section>
  );
}

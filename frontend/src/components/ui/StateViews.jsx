import { AlertTriangle, HelpCircle, Lock, RefreshCw, Sparkles } from "lucide-react";
import { useState } from "react";

export function LoadingSkeleton({ rows = 3 }) {
  return (
    <div className="space-y-3" aria-busy="true" aria-label="Loading content">
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="h-16 w-full animate-pulse rounded-card border border-border bg-bg-soft"
        />
      ))}
    </div>
  );
}

export function EmptyState({ title, description, actionLabel, onAction }) {
  return (
    <div className="rounded-card border border-border bg-surface p-8 text-center shadow-card">
      <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-bg-soft text-primary">
        <Sparkles className="h-5 w-5" aria-hidden="true" />
      </div>
      <h3 className="font-heading text-lg font-semibold text-ink">{title}</h3>
      <p className="mx-auto mt-1.5 max-w-md text-sm text-ink-2">{description}</p>
      {actionLabel && onAction && (
        <button
          type="button"
          onClick={onAction}
          className="mt-4 min-h-[44px] rounded-button bg-primary px-5 py-2.5 text-sm font-semibold text-white hover:bg-primary-hover"
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
}

export function ErrorState({ title = "Could not load data", message, onRetry }) {
  return (
    <div
      role="alert"
      className="rounded-card border border-danger/30 bg-surface p-6 shadow-card"
    >
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-danger" aria-hidden="true" />
        <div>
          <h3 className="font-heading text-base font-semibold text-ink">{title}</h3>
          <p className="mt-1 text-sm text-ink-2">{message}</p>
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="mt-3 inline-flex min-h-[44px] items-center gap-2 rounded-button border border-border bg-bg-soft px-4 py-2 text-sm font-medium text-ink hover:border-primary"
            >
              <RefreshCw className="h-4 w-4" aria-hidden="true" />
              Retry
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

export function PermissionExpiredBanner({ platform = "YouTube", onReconnect }) {
  return (
    <div
      role="alert"
      className="flex flex-wrap items-center justify-between gap-3 rounded-card border border-warning/40 bg-bg-soft p-4"
    >
      <div className="flex items-center gap-3">
        <Lock className="h-5 w-5 text-warning" aria-hidden="true" />
        <div>
          <p className="text-sm font-semibold text-ink">
            {platform} permission expired or was revoked
          </p>
          <p className="text-xs text-ink-2">
            Showing your last synced data. Reconnect to resume updates.
          </p>
        </div>
      </div>
      {onReconnect && (
        <button
          type="button"
          onClick={onReconnect}
          className="min-h-[44px] rounded-button bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-hover"
        >
          Reconnect {platform}
        </button>
      )}
    </div>
  );
}

export function DemoBadge() {
  return (
    <span className="inline-flex items-center rounded-input border border-primary/30 bg-bg-soft px-2.5 py-1 text-xs font-semibold text-primary">
      Demo data
    </span>
  );
}

export function MetricTooltip({ label, definition, guidance }) {
  const [open, setOpen] = useState(false);

  return (
    <span className="relative inline-flex items-center gap-1">
      <span>{label}</span>
      <button
        type="button"
        aria-label={`What is ${label}?`}
        onClick={() => setOpen((v) => !v)}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        className="inline-flex h-5 w-5 items-center justify-center rounded-full text-ink-2 hover:text-primary"
      >
        <HelpCircle className="h-3.5 w-3.5" aria-hidden="true" />
      </button>
      {open && (
        <span
          role="tooltip"
          className="absolute bottom-full left-0 z-30 mb-2 w-64 rounded-input border border-border bg-surface p-3 text-left text-xs text-ink shadow-popover"
        >
          <span className="block font-medium text-ink">{definition}</span>
          {guidance && <span className="mt-1 block text-ink-2">{guidance}</span>}
        </span>
      )}
    </span>
  );
}

export function ConfidenceBadge({ level }) {
  const [open, setOpen] = useState(false);
  const norm = (level || "medium").toLowerCase();
  const styles =
    norm === "high"
      ? "border-success/30 bg-success/10 text-success"
      : norm === "low"
        ? "border-warning/30 bg-warning/10 text-warning"
        : "border-primary/30 bg-bg-soft text-primary";
  const label = norm.charAt(0).toUpperCase() + norm.slice(1);

  return (
    <span className="relative inline-flex">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className={`inline-flex items-center gap-1 rounded-input border px-2.5 py-0.5 text-xs font-semibold ${styles}`}
      >
        <span>{label} confidence</span>
      </button>
      {open && (
        <span
          role="tooltip"
          className="absolute right-0 top-full z-30 mt-1.5 w-60 rounded-input border border-border bg-surface p-2.5 text-xs text-ink-2 shadow-popover"
        >
          Confidence reflects how many videos are in the window and how consistent the pattern is.
        </span>
      )}
    </span>
  );
}

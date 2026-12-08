import { AlertTriangle, Clock, HelpCircle, Info, Lock, RefreshCw, Sparkles } from "lucide-react";
import { useState } from "react";
import { Badge, Button, IconTile } from "./Primitives";

export function LoadingSkeleton({ rows = 3 }) {
  return (
    <div className="space-y-3" aria-busy="true" aria-label="Loading content">
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="card-frosted h-20 w-full animate-pulse rounded-card bg-bg-soft/80"
        />
      ))}
    </div>
  );
}

export function EmptyState({ title, description, actionLabel, onAction }) {
  return (
    <div className="card-frosted rounded-card p-8 text-center">
      <div className="mx-auto mb-3 flex justify-center">
        <IconTile icon={Sparkles} tone="primary" />
      </div>
      <h3 className="font-heading text-lg font-bold text-ink">{title}</h3>
      <p className="mx-auto mt-1.5 max-w-md text-sm text-ink-2">{description}</p>
      {actionLabel && onAction && (
        <Button onClick={onAction} className="mt-5">
          {actionLabel}
        </Button>
      )}
    </div>
  );
}

export function ErrorState({ title = "Could not load data", message, onRetry }) {
  return (
    <div
      role="alert"
      className="card-frosted rounded-card border-danger/30 bg-surface p-6"
    >
      <div className="flex items-start gap-3">
        <IconTile icon={AlertTriangle} tone="danger" size="sm" />
        <div>
          <h3 className="font-heading text-base font-bold text-ink">{title}</h3>
          <p className="mt-1 text-sm text-ink-2">{message}</p>
          {onRetry && (
            <Button variant="outline" size="sm" onClick={onRetry} className="mt-3">
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              Retry
            </Button>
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
      className="card-frosted flex flex-wrap items-center justify-between gap-3 rounded-card border-warning/40 bg-warning-soft/50 p-4"
    >
      <div className="flex items-center gap-3">
        <IconTile icon={Lock} tone="warning" size="sm" />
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
        <Button onClick={onReconnect} size="sm">
          Reconnect {platform}
        </Button>
      )}
    </div>
  );
}

export function QuotaBanner({ label = "Monthly AI quota reached", detail }) {
  return (
    <div
      role="status"
      className="card-frosted flex items-start gap-3 rounded-card border-warning/35 bg-warning-soft/50 p-4"
    >
      <IconTile icon={Clock} tone="warning" size="sm" />
      <div>
        <p className="text-sm font-semibold text-ink">{label}</p>
        {detail && <p className="text-xs text-ink-2">{detail}</p>}
      </div>
    </div>
  );
}

export function UnavailableMetricNotice({ reason }) {
  return (
    <div className="inline-flex items-center gap-2 rounded-input border border-border bg-bg-soft px-3 py-1.5 text-xs text-ink-2">
      <Info className="h-3.5 w-3.5 shrink-0 text-primary" aria-hidden="true" />
      <span>{reason}</span>
    </div>
  );
}

export function DemoBadge() {
  return <Badge tone="primary">Demo data</Badge>;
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
        className="inline-flex h-5 w-5 items-center justify-center rounded-full text-ink-2 hover:bg-primary-soft hover:text-primary"
      >
        <HelpCircle className="h-3.5 w-3.5" aria-hidden="true" />
      </button>
      {open && (
        <span
          role="tooltip"
          className="absolute bottom-full left-0 z-30 mb-2 w-64 rounded-button border border-border bg-surface p-3 text-left text-xs text-ink shadow-popover"
        >
          <span className="block font-semibold text-ink">{definition}</span>
          {guidance && <span className="mt-1 block font-normal text-ink-2">{guidance}</span>}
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
      ? "border-success/30 bg-success-soft text-success"
      : norm === "low"
        ? "border-warning/30 bg-warning-soft text-warning"
        : "border-primary/25 bg-primary-soft text-primary";
  const label = norm.charAt(0).toUpperCase() + norm.slice(1);

  return (
    <span className="relative inline-flex">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className={`inline-flex items-center gap-1 rounded-badge border px-2.5 py-0.5 text-xs font-semibold ${styles}`}
      >
        <span>{label} confidence</span>
      </button>
      {open && (
        <span
          role="tooltip"
          className="absolute right-0 top-full z-30 mt-1.5 w-60 rounded-button border border-border bg-surface p-3 text-xs text-ink-2 shadow-popover"
        >
          Confidence reflects how many videos are in the window and how consistent the pattern is.
        </span>
      )}
    </span>
  );
}

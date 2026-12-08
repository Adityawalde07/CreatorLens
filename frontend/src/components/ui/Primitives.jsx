import { CheckCircle2, Info, X } from "lucide-react";

const BUTTON_VARIANTS = {
  primary:
    "bg-primary text-white shadow-card hover:bg-primary-hover focus-visible:ring-2 focus-visible:ring-primary/30",
  outline:
    "border border-border bg-surface text-ink hover:border-primary hover:bg-bg-soft",
  ghost: "text-ink-2 hover:bg-bg-soft hover:text-ink",
  danger: "border border-danger/40 bg-danger text-white hover:bg-danger/90",
  "danger-outline":
    "border border-danger/30 bg-danger-soft text-danger hover:border-danger hover:bg-danger/10",
};

const BUTTON_SIZES = {
  sm: "min-h-[36px] px-3.5 py-1.5 text-xs",
  md: "min-h-[44px] px-5 py-2.5 text-sm",
};

export function Button({
  variant = "primary",
  size = "md",
  className = "",
  type = "button",
  children,
  ...props
}) {
  return (
    <button
      type={type}
      className={`inline-flex items-center justify-center gap-2 rounded-button font-semibold transition disabled:cursor-not-allowed disabled:opacity-50 ${
        BUTTON_VARIANTS[variant] || BUTTON_VARIANTS.primary
      } ${BUTTON_SIZES[size] || BUTTON_SIZES.md} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}

export function Input({ label, helper, error, id, className = "", ...props }) {
  return (
    <label htmlFor={id} className="block space-y-1.5 text-xs font-medium text-ink-2">
      {label && <span className="block text-ink">{label}</span>}
      <input
        id={id}
        className={`min-h-[44px] w-full rounded-input border bg-surface px-3.5 text-sm text-ink placeholder:text-ink-muted focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/15 ${
          error ? "border-danger" : "border-border"
        } ${className}`}
        {...props}
      />
      {error && <span className="block text-xs text-danger">{error}</span>}
      {!error && helper && <span className="block text-xs text-ink-muted">{helper}</span>}
    </label>
  );
}

export function Select({ label, helper, id, className = "", children, ...props }) {
  return (
    <label htmlFor={id} className="block space-y-1.5 text-xs font-medium text-ink-2">
      {label && <span className="block text-ink">{label}</span>}
      <select
        id={id}
        className={`min-h-[44px] w-full rounded-input border border-border bg-surface px-3 text-sm text-ink focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/15 ${className}`}
        {...props}
      >
        {children}
      </select>
      {helper && <span className="block text-xs text-ink-muted">{helper}</span>}
    </label>
  );
}

export function Toggle({ checked, onChange, label, description, disabled = false }) {
  return (
    <div className="flex items-center justify-between gap-4 rounded-input border border-border bg-bg-soft/60 px-4 py-3">
      <div>
        <p className="text-sm font-medium text-ink">{label}</p>
        {description && <p className="text-xs text-ink-2">{description}</p>}
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={Boolean(checked)}
        aria-label={label}
        disabled={disabled}
        onClick={() => onChange(!checked)}
        className={`relative inline-flex h-7 w-12 shrink-0 cursor-pointer items-center rounded-full border transition ${
          checked ? "border-primary bg-primary" : "border-border bg-border/80"
        } disabled:opacity-50`}
      >
        <span
          className={`inline-block h-5 w-5 transform rounded-full bg-white shadow transition ${
            checked ? "translate-x-6" : "translate-x-1"
          }`}
        />
      </button>
    </div>
  );
}

export function Tabs({ items, value, onChange, variant = "pill", ariaLabel = "Sections" }) {
  if (variant === "underline") {
    return (
      <div
        role="tablist"
        aria-label={ariaLabel}
        className="flex flex-wrap gap-6 border-b border-border"
      >
        {items.map((item) => {
          const active = item.value === value;
          return (
            <button
              key={item.value}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => onChange(item.value)}
              className={`min-h-[44px] border-b-2 px-1 text-sm font-semibold transition ${
                active
                  ? "border-primary text-primary"
                  : "border-transparent text-ink-2 hover:text-ink"
              }`}
            >
              {item.label}
            </button>
          );
        })}
      </div>
    );
  }

  return (
    <div
      role="tablist"
      aria-label={ariaLabel}
      className="inline-flex flex-wrap gap-1.5 rounded-button border border-border bg-bg-soft p-1"
    >
      {items.map((item) => {
        const active = item.value === value;
        return (
          <button
            key={item.value}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onChange(item.value)}
            className={`min-h-[38px] rounded-input px-3.5 py-1.5 text-xs font-semibold transition ${
              active
                ? "bg-primary text-white shadow-card"
                : "text-ink-2 hover:bg-surface hover:text-ink"
            }`}
          >
            {item.label}
          </button>
        );
      })}
    </div>
  );
}

export function Card({ title, subtitle, action, className = "", children }) {
  return (
    <section className={`card-frosted min-w-0 overflow-hidden rounded-card p-5 sm:p-6 ${className}`}>
      {(title || subtitle || action) && (
        <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
          <div>
            {title && <h2 className="font-heading text-lg font-bold text-ink">{title}</h2>}
            {subtitle && <p className="mt-0.5 text-xs text-ink-2">{subtitle}</p>}
          </div>
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

const BADGE_STYLES = {
  primary: "border-primary/20 bg-primary-soft text-primary",
  success: "border-success/20 bg-success-soft text-success",
  warning: "border-warning/25 bg-warning-soft text-warning",
  danger: "border-danger/20 bg-danger-soft text-danger",
  accent: "border-accent/20 bg-accent-soft text-accent",
  neutral: "border-border bg-bg-soft text-ink-2",
};

export function Badge({ tone = "neutral", className = "", children }) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-badge border px-2.5 py-0.5 text-xs font-semibold ${
        BADGE_STYLES[tone] || BADGE_STYLES.neutral
      } ${className}`}
    >
      {children}
    </span>
  );
}

const TILE_STYLES = {
  primary: "bg-primary-soft text-primary",
  accent: "bg-accent-soft text-accent",
  success: "bg-success-soft text-success",
  warning: "bg-warning-soft text-warning",
  danger: "bg-danger-soft text-danger",
};

export function IconTile({ icon: Icon, tone = "primary", size = "md" }) {
  const dim = size === "sm" ? "h-9 w-9" : "h-11 w-11";
  const iconDim = size === "sm" ? "h-4 w-4" : "h-5 w-5";
  return (
    <span
      className={`inline-flex shrink-0 items-center justify-center rounded-button ${dim} ${
        TILE_STYLES[tone] || TILE_STYLES.primary
      }`}
    >
      {Icon && <Icon className={iconDim} aria-hidden="true" />}
    </span>
  );
}

export function Modal({ open, onClose, title, children }) {
  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-ink/40 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label={title}
    >
      <div className="w-full max-w-md rounded-card border border-border bg-surface p-6 shadow-popover">
        <div className="mb-4 flex items-center justify-between gap-2">
          <h3 className="font-heading text-lg font-bold text-ink">{title}</h3>
          <button
            type="button"
            aria-label="Close modal"
            onClick={onClose}
            className="rounded-input p-1.5 text-ink-2 hover:bg-bg-soft"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function Toast({ message, tone = "success", onDismiss }) {
  if (!message) return null;
  const isError = tone === "danger";
  return (
    <div
      role="status"
      className={`flex items-center justify-between gap-3 rounded-button border px-4 py-3 text-xs font-medium shadow-card ${
        isError
          ? "border-danger/30 bg-danger-soft text-danger"
          : "border-primary/20 bg-primary-soft text-ink"
      }`}
    >
      <span className="inline-flex items-center gap-2">
        {isError ? (
          <Info className="h-4 w-4 shrink-0 text-danger" />
        ) : (
          <CheckCircle2 className="h-4 w-4 shrink-0 text-primary" />
        )}
        {message}
      </span>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss message"
          className="rounded p-1 hover:bg-white/60"
        >
          <X className="h-3.5 w-3.5" />
        </button>
      )}
    </div>
  );
}

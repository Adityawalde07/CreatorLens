import { Menu } from "lucide-react";
import { Link } from "react-router-dom";
import { DemoBadge } from "./StateViews";

export default function TopBar({ title, subtitle, isDemo, user, onOpenMenu, rightSlot }) {
  return (
    <header className="sticky top-0 z-20 border-b border-border bg-surface/85 px-4 py-3.5 backdrop-blur-md sm:px-6">
      <div className="mx-auto flex max-w-content flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button
            type="button"
            aria-label="Open navigation"
            onClick={onOpenMenu}
            className="flex h-11 w-11 items-center justify-center rounded-button border border-border bg-surface text-ink hover:border-primary lg:hidden"
          >
            <Menu className="h-5 w-5" />
          </button>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="font-heading text-xl font-bold text-ink sm:text-2xl">{title}</h1>
              {isDemo && <DemoBadge />}
            </div>
            {subtitle && <p className="text-xs text-ink-2 sm:text-sm">{subtitle}</p>}
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          {rightSlot}
          {user && !user.email_verified_at && (
            <Link
              to="/verify-email"
              className="rounded-button border border-warning/40 bg-warning-soft px-3.5 py-2 text-xs font-semibold text-warning hover:border-warning"
            >
              Verify email
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}

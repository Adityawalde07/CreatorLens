import {
  BarChart3,
  BookOpen,
  CalendarDays,
  FlaskConical,
  LayoutDashboard,
  Link2,
  LogOut,
  MessageSquare,
  Settings,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { Link, NavLink } from "react-router-dom";
import { PRODUCT_NAME } from "../../lib/constants";

export const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/analytics", label: "AI Analytics", icon: BarChart3 },
  { to: "/assistant", label: "AI Assistant", icon: MessageSquare },
  { to: "/recommendations", label: "Recommendations", icon: Sparkles },
  { to: "/growth", label: "Growth Tracking", icon: TrendingUp },
  { to: "/learning", label: "Learning Path", icon: BookOpen },
  { to: "/experiments", label: "Experiment Lab", icon: FlaskConical },
  { to: "/reports", label: "Calendar & Reports", icon: CalendarDays },
  { to: "/connections", label: "Connections", icon: Link2 },
  { to: "/settings", label: "Settings", icon: Settings },
];

export default function Sidebar({ user, profile, onLogout, onNavigate }) {
  return (
    <div className="flex h-full flex-col justify-between p-4">
      <div>
        <Link to="/dashboard" className="flex items-center gap-2.5 px-2 py-2">
          <span className="inline-flex h-9 w-9 items-center justify-center rounded-button bg-primary text-sm font-bold text-white shadow-card">
            CL
          </span>
          <span className="font-heading text-lg font-extrabold tracking-tight text-ink">
            {PRODUCT_NAME}
          </span>
        </Link>

        <nav aria-label="Main navigation" className="mt-6 space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={onNavigate}
              className={({ isActive }) =>
                `flex min-h-[42px] items-center gap-3 rounded-button px-3.5 py-2 text-sm font-medium transition ${
                  isActive
                    ? "bg-primary text-white shadow-card"
                    : "text-ink-2 hover:bg-surface/80 hover:text-ink"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
      </div>

      <div className="mt-6 space-y-3">
        <div className="card-frosted rounded-card p-3.5">
          <div className="flex items-center gap-2.5">
            <span className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary-soft font-heading text-sm font-bold text-primary">
              {(profile?.display_name || user?.email || "C").charAt(0).toUpperCase()}
            </span>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-ink">
                {profile?.display_name || "Creator"}
              </p>
              <p className="truncate text-xs text-ink-2">{user?.email}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onLogout}
            className="mt-3 flex min-h-[40px] w-full items-center justify-center gap-2 rounded-button border border-border bg-bg-soft px-3 py-1.5 text-xs font-semibold text-ink transition hover:border-primary hover:bg-surface"
          >
            <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
            Sign out
          </button>
        </div>
      </div>
    </div>
  );
}

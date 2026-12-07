import {
  BarChart3,
  BookOpen,
  CalendarDays,
  FlaskConical,
  LayoutDashboard,
  Link2,
  LogOut,
  Menu,
  MessageSquare,
  Settings,
  Sparkles,
  TrendingUp,
  X,
} from "lucide-react";
import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { PRODUCT_NAME } from "../lib/constants";
import { DemoBadge } from "./ui/StateViews";

const NAV_ITEMS = [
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

export default function AppShell({ title, subtitle, isDemo = false, children }) {
  const { user, profile, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const navContent = (
    <div className="flex h-full flex-col justify-between p-4">
      <div>
        <Link to="/dashboard" className="flex items-center gap-2.5 px-2 py-2">
          <span className="inline-flex h-8 w-8 items-center justify-center rounded-input bg-primary text-sm font-bold text-white">
            CL
          </span>
          <span className="font-heading text-lg font-bold text-ink">{PRODUCT_NAME}</span>
        </Link>

        <nav aria-label="Main navigation" className="mt-6 space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex min-h-[44px] items-center gap-3 rounded-button px-3 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-primary text-white shadow-card"
                    : "text-ink-2 hover:bg-surface hover:text-ink"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
      </div>

      <div className="mt-6 rounded-card border border-border bg-surface p-3">
        <p className="truncate text-sm font-semibold text-ink">
          {profile?.display_name || "Creator"}
        </p>
        <p className="truncate text-xs text-ink-2">{user?.email}</p>
        <button
          type="button"
          onClick={handleLogout}
          className="mt-3 flex min-h-[44px] w-full items-center justify-center gap-2 rounded-button border border-border bg-bg-soft px-3 py-2 text-xs font-semibold text-ink hover:border-primary"
        >
          <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
          Sign out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-bg text-ink lg:flex">
      {/* Desktop sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-border bg-bg-soft lg:block">
        {navContent}
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-ink/40"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-72 max-w-[85vw] bg-bg-soft shadow-popover">
            <button
              type="button"
              aria-label="Close navigation"
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-3 flex h-10 w-10 items-center justify-center rounded-input text-ink-2"
            >
              <X className="h-5 w-5" />
            </button>
            {navContent}
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="border-b border-border bg-surface px-4 py-3 sm:px-6">
          <div className="mx-auto flex max-w-content items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <button
                type="button"
                aria-label="Open navigation"
                onClick={() => setMobileOpen(true)}
                className="flex h-11 w-11 items-center justify-center rounded-input border border-border text-ink lg:hidden"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div>
                <div className="flex items-center gap-2">
                  <h1 className="font-heading text-xl font-bold text-ink">{title}</h1>
                  {isDemo && <DemoBadge />}
                </div>
                {subtitle && <p className="text-xs text-ink-2 sm:text-sm">{subtitle}</p>}
              </div>
            </div>

            {user && !user.email_verified_at && (
              <Link
                to="/verify-email"
                className="rounded-button border border-warning/40 bg-bg-soft px-3 py-1.5 text-xs font-semibold text-warning hover:border-warning"
              >
                Verify email
              </Link>
            )}
          </div>
        </header>

        <main className="mx-auto w-full max-w-content flex-1 px-4 py-6 sm:px-6">
          {children}
        </main>
      </div>
    </div>
  );
}

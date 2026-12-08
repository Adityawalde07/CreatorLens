import { X } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import Sidebar from "./ui/Sidebar";
import TopBar from "./ui/TopBar";

export default function AppShell({ title, subtitle, isDemo = false, topBarRight, children }) {
  const { user, profile, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="bg-lavender-canvas min-h-screen text-ink lg:flex">
      <aside className="hidden w-64 shrink-0 border-r border-border bg-bg-soft/90 lg:block">
        <Sidebar user={user} profile={profile} onLogout={handleLogout} />
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-ink/40 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-72 max-w-[85vw] bg-bg-soft shadow-popover">
            <button
              type="button"
              aria-label="Close navigation"
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-3 flex h-10 w-10 items-center justify-center rounded-input text-ink-2 hover:bg-surface"
            >
              <X className="h-5 w-5" />
            </button>
            <Sidebar
              user={user}
              profile={profile}
              onLogout={handleLogout}
              onNavigate={() => setMobileOpen(false)}
            />
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar
          title={title}
          subtitle={subtitle}
          isDemo={isDemo}
          user={user}
          onOpenMenu={() => setMobileOpen(true)}
          rightSlot={topBarRight}
        />
        <main className="mx-auto w-full max-w-content flex-1 px-4 py-6 sm:px-6">{children}</main>
      </div>
    </div>
  );
}

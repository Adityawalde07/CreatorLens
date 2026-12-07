import { useEffect, useState } from "react";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import ErrorBoundary from "./components/ErrorBoundary";
import ProtectedRoute from "./components/ProtectedRoute";
import { DemoBadge } from "./components/ui/StateViews";
import { AuthProvider } from "./context/AuthContext";
import api from "./lib/api";
import { PRODUCT_NAME } from "./lib/constants";
import AuthPage from "./pages/AuthPage";
import ConnectionsPage from "./pages/ConnectionsPage";
import ForgotPasswordPage from "./pages/ForgotPasswordPage";
import ModuleRouteView from "./pages/ModuleRouteView";
import OnboardingPage from "./pages/OnboardingPage";
import ResetPasswordPage from "./pages/ResetPasswordPage";
import VerifyEmailPage from "./pages/VerifyEmailPage";

function HomePage() {
  const [demo, setDemo] = useState(null);
  const [health, setHealth] = useState(null);

  useEffect(() => {
    let active = true;
    api
      .get("/health")
      .then((res) => {
        if (active) setHealth(res.data);
      })
      .catch(() => {});
    api
      .get("/demo/overview")
      .then((res) => {
        if (active) setDemo(res.data);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="min-h-screen bg-bg text-ink">
      <header className="border-b border-border bg-surface">
        <div className="mx-auto flex max-w-content items-center justify-between px-4 py-4">
          <div className="flex items-center gap-2">
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-input bg-primary text-sm font-bold text-white">
              CL
            </span>
            <span className="font-heading text-lg font-bold">{PRODUCT_NAME}</span>
          </div>
          <nav className="flex items-center gap-4 text-sm font-medium text-ink-2">
            <Link to="/login" className="hover:text-primary">
              Login
            </Link>
            <Link
              to="/signup"
              className="rounded-button bg-primary px-4 py-2 text-white hover:bg-primary-hover"
            >
              Get Started Free
            </Link>
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-content px-4 py-12 space-y-8">
        <div className="rounded-card border border-border bg-bg-soft p-8 shadow-card">
          <h1 className="font-heading text-3xl font-bold text-ink sm:text-4xl">
            Understand your content. Grow with confidence.
          </h1>
          <p className="mt-3 max-w-2xl text-base text-ink-2">
            Connect YouTube or Instagram through official OAuth, diagnose weaknesses with
            evidence and confidence, and measure whether recommendations actually worked.
          </p>
          <div className="mt-6 flex flex-wrap items-center gap-3">
            <Link
              to="/signup"
              className="inline-flex min-h-[44px] items-center rounded-button bg-primary px-5 py-2.5 text-sm font-semibold text-white hover:bg-primary-hover"
            >
              Start Free Analysis
            </Link>
            {health && (
              <span className="inline-flex items-center rounded-input border border-border bg-surface px-3 py-1.5 text-xs text-success">
                API connected: {health.product} ({health.env})
              </span>
            )}
          </div>
        </div>

        {demo && (
          <section className="rounded-card border border-border bg-surface p-6 shadow-card">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-heading text-lg font-bold text-ink">
                Interactive Preview: {demo.channel.title}
              </h2>
              <DemoBadge />
            </div>
            <p className="mt-1 text-xs text-ink-2">{demo.disclaimer}</p>
            <div className="mt-4 grid gap-4 sm:grid-cols-3">
              <div className="rounded-input border border-border bg-bg-soft p-4">
                <p className="text-xs text-ink-2">28-Day Views</p>
                <p className="mt-1 font-heading text-2xl font-bold text-ink">
                  {demo.overview.views.toLocaleString()}
                </p>
              </div>
              <div className="rounded-input border border-border bg-bg-soft p-4">
                <p className="text-xs text-ink-2">Followers / Subscribers</p>
                <p className="mt-1 font-heading text-2xl font-bold text-ink">
                  {demo.channel.followers.toLocaleString()}
                </p>
              </div>
              <div className="rounded-input border border-border bg-bg-soft p-4">
                <p className="text-xs text-ink-2">Detected Findings</p>
                <p className="mt-1 font-heading text-2xl font-bold text-ink">
                  {demo.sample_findings.length}
                </p>
              </div>
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<AuthPage initialMode="login" />} />
            <Route path="/signup" element={<AuthPage initialMode="signup" />} />
            <Route path="/verify-email" element={<VerifyEmailPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password" element={<ResetPasswordPage />} />
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <ModuleRouteView
                    title="Dashboard"
                    subtitle="Channel overview, recent trends, and next steps"
                  />
                </ProtectedRoute>
              }
            />
            <Route
              path="/analytics"
              element={
                <ProtectedRoute>
                  <ModuleRouteView
                    title="AI Analytics"
                    subtitle="Detailed findings, evidence, and heatmaps"
                  />
                </ProtectedRoute>
              }
            />
            <Route
              path="/assistant"
              element={
                <ProtectedRoute>
                  <ModuleRouteView
                    title="AI Assistant"
                    subtitle="Ask questions grounded in your own channel metrics"
                  />
                </ProtectedRoute>
              }
            />
            <Route
              path="/recommendations"
              element={
                <ProtectedRoute>
                  <ModuleRouteView
                    title="Recommendations"
                    subtitle="Actionable suggestions drawn from your channel history"
                  />
                </ProtectedRoute>
              }
            />
            <Route
              path="/growth"
              element={
                <ProtectedRoute>
                  <ModuleRouteView
                    title="Growth Tracking"
                    subtitle="Goals, recommendation outcomes, and observed changes"
                  />
                </ProtectedRoute>
              }
            />
            <Route
              path="/learning"
              element={
                <ProtectedRoute>
                  <ModuleRouteView
                    title="Learning Path"
                    subtitle="Your 30-day personalized improvement plan"
                  />
                </ProtectedRoute>
              }
            />
            <Route
              path="/experiments"
              element={
                <ProtectedRoute>
                  <ModuleRouteView
                    title="Experiment Lab"
                    subtitle="Log hypotheses and compare treated vs control videos"
                  />
                </ProtectedRoute>
              }
            />
            <Route
              path="/reports"
              element={
                <ProtectedRoute>
                  <ModuleRouteView
                    title="Calendar & Reports"
                    subtitle="Content schedule and downloadable PDF reports"
                  />
                </ProtectedRoute>
              }
            />
            <Route
              path="/onboarding"
              element={
                <ProtectedRoute>
                  <OnboardingPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/connections"
              element={
                <ProtectedRoute>
                  <ConnectionsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/settings"
              element={
                <ProtectedRoute>
                  <ModuleRouteView
                    title="Settings & Security"
                    subtitle="2FA, active sessions, consents, export, and account deletion"
                  />
                </ProtectedRoute>
              }
            />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ErrorBoundary>
  );
}

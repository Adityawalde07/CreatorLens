import { ShieldCheck } from "lucide-react";
import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { AuthShowcaseIllustration } from "../components/illustrations/CreatorIllustrations";
import { Badge, Button, Input, Tabs } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { getErrorMessage } from "../lib/api";
import { PRODUCT_NAME } from "../lib/constants";

export default function AuthPage({ initialMode = "login" }) {
  const [mode, setMode] = useState(initialMode);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [totpCode, setTotpCode] = useState("");
  const [needs2FA, setNeeds2FA] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");

  const { login, register } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const handleModeChange = (nextMode) => {
    setMode(nextMode);
    setError("");
    if (nextMode === "signup") setNeeds2FA(false);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setInfo("");
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login({ email, password, totpCode: needs2FA ? totpCode : null });
        const dest = location.state?.from || "/dashboard";
        navigate(dest, { replace: true });
      } else {
        await register({ email, password, displayName });
        setInfo("Account created! Check your email for the verification link, then sign in.");
        setMode("login");
        setPassword("");
      }
    } catch (err) {
      if (err?.response?.data?.extra?.two_factor_required) {
        setNeeds2FA(true);
        setError("Enter your 6-digit authenticator code (or recovery code) to continue.");
      } else {
        setError(getErrorMessage(err));
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="bg-lavender-canvas min-h-screen px-4 py-8 sm:flex sm:items-center sm:justify-center">
      <div className="grid w-full max-w-4xl overflow-hidden rounded-card border border-border bg-surface shadow-popover md:grid-cols-2">
        {/* Dark indigo-violet left panel matching mockup #1 */}
        <div className="bg-auth-panel flex flex-col justify-between p-8 text-white">
          <div>
            <Link to="/" className="inline-flex items-center gap-2.5">
              <span className="inline-flex h-10 w-10 items-center justify-center rounded-button bg-primary text-sm font-bold text-white shadow-card">
                CL
              </span>
              <div>
                <span className="font-heading text-xl font-extrabold tracking-tight">
                  {PRODUCT_NAME}
                </span>
                <p className="text-xs text-white/75">Analyze. Improve. Grow.</p>
              </div>
            </Link>
          </div>

          <div className="my-6 space-y-4 text-center">
            <p className="font-heading text-lg font-semibold leading-snug text-white/95">
              Turn your content into a growing community with evidence-backed insights.
            </p>
            <AuthShowcaseIllustration />
          </div>

          <div className="flex items-center gap-2.5 rounded-button border border-white/15 bg-white/5 px-3.5 py-2.5 text-xs text-white/80">
            <ShieldCheck className="h-4 w-4 shrink-0 text-primary-soft" aria-hidden="true" />
            <span>Official OAuth connections only — we never ask for social passwords.</span>
          </div>
        </div>

        {/* Clean form right panel */}
        <div className="p-6 sm:p-8">
          <Tabs
            ariaLabel="Authentication mode"
            value={mode}
            onChange={handleModeChange}
            variant="underline"
            items={[
              { value: "login", label: "Login" },
              { value: "signup", label: "Sign Up" },
            ]}
          />

          <div className="mt-6">
            <h1 className="font-heading text-2xl font-bold text-ink">
              {mode === "login" ? "Welcome back" : "Create your creator account"}
            </h1>
            <p className="mt-1 text-sm text-ink-2">
              {mode === "login"
                ? "Sign in to review your channel findings and tracking plan."
                : "Verify your email, then connect YouTube via official OAuth."}
            </p>
          </div>

          {error && (
            <div
              role="alert"
              className="mt-4 rounded-button border border-danger/30 bg-danger-soft px-3.5 py-2.5 text-sm text-danger"
            >
              {error}
            </div>
          )}

          {info && (
            <div
              role="status"
              className="mt-4 rounded-button border border-success/30 bg-success-soft px-3.5 py-2.5 text-sm text-success"
            >
              {info}{" "}
              <Link to="/verify-email" className="font-semibold underline">
                Verify email
              </Link>
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            {mode === "signup" && (
              <Input
                id="displayName"
                label="Creator or channel name"
                type="text"
                required
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                placeholder="Asha"
              />
            )}

            <Input
              id="email"
              label="Email address"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
            />

            <div>
              <div className="mb-1.5 flex items-center justify-between">
                <label htmlFor="password" className="text-xs font-medium text-ink">
                  Password
                </label>
                {mode === "login" && (
                  <Link
                    to="/forgot-password"
                    className="text-xs font-semibold text-primary hover:underline"
                  >
                    Forgot password?
                  </Link>
                )}
              </div>
              <Input
                id="password"
                type="password"
                required
                autoComplete={mode === "login" ? "current-password" : "new-password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••••"
                helper={
                  mode === "signup"
                    ? "At least 10 characters; avoid common breached passwords or your email name."
                    : undefined
                }
              />
            </div>

            {mode === "login" && needs2FA && (
              <Input
                id="totpCode"
                label="Two-factor authentication code"
                type="text"
                required
                value={totpCode}
                onChange={(e) => setTotpCode(e.target.value)}
                placeholder="123456"
              />
            )}

            {mode === "login" && import.meta.env.VITE_DEMO_MODE !== "false" && (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-button border border-primary/20 bg-bg-soft px-3.5 py-2.5 text-xs">
                <div className="space-y-0.5">
                  <div className="flex items-center gap-1.5">
                    <Badge tone="primary">Demo data</Badge>
                    <span className="font-semibold text-ink">Try pre-seeded account</span>
                  </div>
                  <p className="text-ink-2">
                    ID: <code className="font-semibold text-ink">asha@example.com</code> · Password:{" "}
                    <code className="font-semibold text-ink">CreatorStudio!2026</code>
                  </p>
                </div>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => {
                    setEmail("asha@example.com");
                    setPassword("CreatorStudio!2026");
                    setError("");
                  }}
                >
                  Fill Demo
                </Button>
              </div>
            )}

            <Button type="submit" disabled={submitting} className="w-full">
              {submitting
                ? "Please wait…"
                : mode === "login"
                  ? "Login"
                  : "Create Account"}
            </Button>
          </form>

          <p className="mt-5 text-center text-xs text-ink-2">
            By continuing, you agree to our Privacy Policy &amp; Terms (template drafts in{" "}
            <code>docs/legal/</code>).
          </p>
        </div>
      </div>
    </div>
  );
}

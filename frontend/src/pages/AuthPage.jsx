import { ShieldCheck } from "lucide-react";
import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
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
        setInfo(
          "Account created! Check your email for the verification link, then sign in."
        );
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
    <div className="min-h-screen bg-bg-soft px-4 py-8 sm:flex sm:items-center sm:justify-center">
      <div className="grid w-full max-w-4xl overflow-hidden rounded-card border border-border bg-surface shadow-popover md:grid-cols-2">
        {/* Brand left panel matching mockup #1 */}
        <div className="flex flex-col justify-between bg-ink p-8 text-white">
          <div>
            <Link to="/" className="inline-flex items-center gap-2.5">
              <span className="inline-flex h-9 w-9 items-center justify-center rounded-input bg-primary text-sm font-bold text-white">
                CL
              </span>
              <span className="font-heading text-xl font-bold">{PRODUCT_NAME}</span>
            </Link>
            <p className="mt-2 text-sm text-white/80">Analyze. Improve. Grow.</p>
          </div>

          <div className="my-10">
            <h2 className="font-heading text-2xl font-bold leading-snug">
              Understand your content and test what actually works.
            </h2>
            <p className="mt-3 text-sm text-white/80">
              Official OAuth connections only. Your tokens stay encrypted, and every
              recommendation shows its evidence and confidence.
            </p>
          </div>

          <div className="flex items-center gap-2 text-xs text-white/75">
            <ShieldCheck className="h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
            <span>Private by design — we never ask for social media passwords.</span>
          </div>
        </div>

        {/* Form right panel */}
        <div className="p-6 sm:p-8">
          <div role="tablist" aria-label="Authentication mode" className="grid grid-cols-2 gap-2 rounded-button bg-bg-soft p-1">
            <button
              type="button"
              role="tab"
              aria-selected={mode === "login"}
              onClick={() => {
                setMode("login");
                setError("");
              }}
              className={`min-h-[44px] rounded-input text-sm font-semibold transition-colors ${
                mode === "login"
                  ? "bg-surface text-ink shadow-card"
                  : "text-ink-2 hover:text-ink"
              }`}
            >
              Login
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === "signup"}
              onClick={() => {
                setMode("signup");
                setError("");
                setNeeds2FA(false);
              }}
              className={`min-h-[44px] rounded-input text-sm font-semibold transition-colors ${
                mode === "signup"
                  ? "bg-surface text-ink shadow-card"
                  : "text-ink-2 hover:text-ink"
              }`}
            >
              Sign Up
            </button>
          </div>

          <div className="mt-6">
            <h1 className="font-heading text-2xl font-bold text-ink">
              {mode === "login" ? "Welcome back" : "Create your creator account"}
            </h1>
            <p className="mt-1 text-sm text-ink-2">
              {mode === "login"
                ? "Sign in to review your channel findings and tracking plan."
                : "Connect YouTube after you verify your email."}
            </p>
          </div>

          {error && (
            <div
              role="alert"
              className="mt-4 rounded-input border border-danger/40 bg-danger/5 px-3.5 py-2.5 text-sm text-danger"
            >
              {error}
            </div>
          )}

          {info && (
            <div
              role="status"
              className="mt-4 rounded-input border border-success/40 bg-success/5 px-3.5 py-2.5 text-sm text-success"
            >
              {info}{" "}
              <Link to="/verify-email" className="font-semibold underline">
                Verify email
              </Link>
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            {mode === "signup" && (
              <div>
                <label htmlFor="displayName" className="block text-sm font-medium text-ink">
                  Creator or channel name
                </label>
                <input
                  id="displayName"
                  type="text"
                  required
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="Asha"
                  className="mt-1 w-full rounded-input border border-border bg-surface px-3.5 py-2.5 text-sm text-ink"
                />
              </div>
            )}

            <div>
              <label htmlFor="email" className="block text-sm font-medium text-ink">
                Email address
              </label>
              <input
                id="email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="mt-1 w-full rounded-input border border-border bg-surface px-3.5 py-2.5 text-sm text-ink"
              />
            </div>

            <div>
              <div className="flex items-center justify-between">
                <label htmlFor="password" className="block text-sm font-medium text-ink">
                  Password
                </label>
                {mode === "login" && (
                  <Link
                    to="/forgot-password"
                    className="text-xs font-medium text-primary hover:underline"
                  >
                    Forgot password?
                  </Link>
                )}
              </div>
              <input
                id="password"
                type="password"
                required
                autoComplete={mode === "login" ? "current-password" : "new-password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••••"
                className="mt-1 w-full rounded-input border border-border bg-surface px-3.5 py-2.5 text-sm text-ink"
              />
              {mode === "signup" && (
                <p className="mt-1 text-xs text-ink-2">
                  Use at least 10 characters. Avoid common breached passwords or your email name.
                </p>
              )}
            </div>

            {mode === "login" && needs2FA && (
              <div>
                <label htmlFor="totpCode" className="block text-sm font-medium text-ink">
                  Two-factor authentication code
                </label>
                <input
                  id="totpCode"
                  type="text"
                  required
                  value={totpCode}
                  onChange={(e) => setTotpCode(e.target.value)}
                  placeholder="123456"
                  className="mt-1 w-full rounded-input border border-border bg-surface px-3.5 py-2.5 text-sm text-ink"
                />
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="min-h-[44px] w-full rounded-button bg-primary px-4 py-2.5 text-sm font-semibold text-white hover:bg-primary-hover disabled:opacity-60"
            >
              {submitting
                ? "Please wait…"
                : mode === "login"
                  ? "Login"
                  : "Create Account"}
            </button>
          </form>

          <p className="mt-5 text-center text-xs text-ink-2">
            By continuing, you agree to our Privacy Policy & Terms (template drafts in{" "}
            <code>docs/legal/</code>).
          </p>
        </div>
      </div>
    </div>
  );
}

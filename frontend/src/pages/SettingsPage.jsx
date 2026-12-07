import { Download, KeyRound, ShieldAlert, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import AppShell from "../components/AppShell";
import { ErrorState, LoadingSkeleton } from "../components/ui/StateViews";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../lib/api";

const CONSENT_TYPES = [
  { type: "analytics_sync", label: "Sync analytics snapshots automatically", required: false },
  {
    type: "model_training",
    label: "Allow anonymized contribution to pooled beginner benchmarks (optional, off by default)",
    required: false,
  },
];

export default function SettingsPage() {
  const { logout, refreshMe } = useAuth();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  // Profile
  const [displayName, setDisplayName] = useState("");
  const [niche, setNiche] = useState("");
  const [language, setLanguage] = useState("en");
  const [timezone, setTimezone] = useState("UTC");
  const [totpEnabled, setTotpEnabled] = useState(false);

  // 2FA setup
  const [setup2fa, setSetup2fa] = useState(null);
  const [totpCode, setTotpCode] = useState("");
  const [disablePwd, setDisablePwd] = useState("");
  const [disableCode, setDisableCode] = useState("");

  // Sessions & Consents
  const [sessions, setSessions] = useState([]);
  const [consents, setConsents] = useState([]);

  // Account deletion
  const [deleteConfirm, setDeleteConfirm] = useState("");

  const loadSettings = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [meRes, sessRes, consRes] = await Promise.all([
        api.get("/me"),
        api.get("/auth/sessions").catch(() => ({ data: [] })),
        api.get("/me/consents").catch(() => ({ data: [] })),
      ]);
      const me = meRes.data;
      setDisplayName(me?.profile?.display_name || "");
      setNiche(me?.profile?.niche || "");
      setLanguage(me?.profile?.language || "en");
      setTimezone(me?.profile?.timezone || "UTC");
      setTotpEnabled(Boolean(me?.user?.totp_enabled));
      setSessions(sessRes.data || []);
      setConsents(consRes.data || []);
    } catch (err) {
      setError(getErrorMessage(err, "Could not load settings."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSettings();
  }, [loadSettings]);

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setNotice("");
    setError("");
    try {
      await api.patch("/me", {
        display_name: displayName.trim() || undefined,
        niche: niche.trim() || null,
        language,
        timezone: timezone.trim() || "UTC",
      });
      await refreshMe();
      setNotice("Profile settings updated.");
    } catch (err) {
      setError(getErrorMessage(err, "Failed to update profile."));
    }
  };

  const handleStart2fa = async () => {
    try {
      const res = await api.post("/auth/2fa/enable");
      setSetup2fa(res.data);
    } catch (err) {
      setError(getErrorMessage(err, "Could not start 2FA setup."));
    }
  };

  const handleVerify2fa = async (e) => {
    e.preventDefault();
    try {
      await api.post("/auth/2fa/verify", { code: totpCode.trim() });
      setTotpEnabled(true);
      setSetup2fa(null);
      setTotpCode("");
      setNotice("Two-factor authentication enabled.");
    } catch (err) {
      setError(getErrorMessage(err, "Invalid 2FA verification code."));
    }
  };

  const handleDisable2fa = async (e) => {
    e.preventDefault();
    try {
      await api.post("/auth/2fa/disable", {
        password: disablePwd,
        code: disableCode.trim(),
      });
      setTotpEnabled(false);
      setDisablePwd("");
      setDisableCode("");
      setNotice("Two-factor authentication disabled.");
    } catch (err) {
      setError(getErrorMessage(err, "Could not disable 2FA."));
    }
  };

  const handleRevokeSession = async (sessionId) => {
    try {
      await api.delete(`/auth/sessions/${sessionId}`);
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
      setNotice("Session revoked.");
    } catch (err) {
      setError(getErrorMessage(err, "Failed to revoke session."));
    }
  };

  const getConsentState = (type) => {
    const found = consents.find((c) => c.type === type);
    return found ? Boolean(found.granted) : false;
  };

  const handleToggleConsent = async (type, granted) => {
    try {
      const res = await api.put("/me/consents", {
        consents: [{ type, granted, version: "v1.0" }],
      });
      setConsents(res.data || []);
      setNotice(`Consent preference saved (${type}).`);
    } catch (err) {
      setError(getErrorMessage(err, "Could not update consent."));
    }
  };

  const handleExport = async (format) => {
    try {
      const res = await api.get("/me/export", {
        params: { format },
        responseType: "blob",
      });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = `creatorlens-export.${format}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(getErrorMessage(err, "Data export failed."));
    }
  };

  const handleDeleteAccount = async (e) => {
    e.preventDefault();
    if (deleteConfirm !== "DELETE") return;
    try {
      await api.delete("/me", { data: { confirmation: "DELETE" } });
      await logout();
      navigate("/");
    } catch (err) {
      setError(getErrorMessage(err, "Account deletion failed."));
    }
  };

  return (
    <AppShell
      title="Settings & Security"
      subtitle="Manage profile, two-factor authentication, sessions, privacy consents, and export"
    >
      {loading && <LoadingSkeleton rows={4} />}
      {!loading && error && <ErrorState message={error} onRetry={loadSettings} />}

      {!loading && (
        <div className="space-y-6">
          {notice && (
            <div className="rounded-input border border-border bg-bg-soft px-4 py-2.5 text-xs font-medium text-ink">
              {notice}
            </div>
          )}

          {/* Profile */}
          <form
            onSubmit={handleSaveProfile}
            className="rounded-card border border-border bg-surface p-6 shadow-card space-y-4"
          >
            <h2 className="font-heading text-lg font-bold text-ink">Creator Profile</h2>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="block space-y-1 text-xs font-medium text-ink-2">
                <span>Display Name</span>
                <input
                  aria-label="Display Name"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  className="min-h-[42px] w-full rounded-input border border-border px-3 text-sm text-ink"
                />
              </label>
              <label className="block space-y-1 text-xs font-medium text-ink-2">
                <span>Primary Niche</span>
                <input
                  aria-label="Primary Niche"
                  value={niche}
                  onChange={(e) => setNiche(e.target.value)}
                  placeholder="e.g., Tech tutorials, cooking"
                  className="min-h-[42px] w-full rounded-input border border-border px-3 text-sm text-ink"
                />
              </label>
              <label className="block space-y-1 text-xs font-medium text-ink-2">
                <span>Assistant &amp; Brief Language</span>
                <select
                  aria-label="Language"
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                  className="min-h-[42px] w-full rounded-input border border-border bg-surface px-3 text-sm text-ink"
                >
                  <option value="en">English</option>
                  <option value="hi">Hindi (हिन्दी)</option>
                  <option value="mr">Marathi (मराठी)</option>
                  <option value="hinglish">Hinglish</option>
                </select>
              </label>
              <label className="block space-y-1 text-xs font-medium text-ink-2">
                <span>Timezone</span>
                <input
                  aria-label="Timezone"
                  value={timezone}
                  onChange={(e) => setTimezone(e.target.value)}
                  className="min-h-[42px] w-full rounded-input border border-border px-3 text-sm text-ink"
                />
              </label>
            </div>
            <button
              type="submit"
              className="min-h-[42px] rounded-button bg-primary px-5 text-sm font-semibold text-white hover:bg-primary-hover"
            >
              Save Profile
            </button>
          </form>

          {/* 2FA */}
          <section className="rounded-card border border-border bg-surface p-6 shadow-card space-y-4">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <KeyRound className="h-5 w-5 text-primary" aria-hidden="true" />
                <h2 className="font-heading text-lg font-bold text-ink">
                  Two-Factor Authentication (TOTP)
                </h2>
              </div>
              <span className="rounded-badge border border-border bg-bg-soft px-2.5 py-1 text-xs font-semibold text-ink">
                {totpEnabled ? "Enabled" : "Disabled"}
              </span>
            </div>

            {!totpEnabled && !setup2fa && (
              <button
                type="button"
                onClick={handleStart2fa}
                className="min-h-[40px] rounded-button border border-primary bg-surface px-4 text-xs font-semibold text-primary hover:bg-bg-soft"
              >
                Enable Two-Factor Authentication
              </button>
            )}

            {setup2fa && (
              <form onSubmit={handleVerify2fa} className="space-y-3 rounded-input border border-border bg-bg-soft p-4">
                <p className="text-xs text-ink">
                  Scan this QR code with an authenticator app and save your one-time recovery codes:
                </p>
                {setup2fa.qr_data_url && (
                  <img
                    src={setup2fa.qr_data_url}
                    alt="Two-factor authenticator QR code"
                    className="h-36 w-36 rounded-input border border-border bg-white p-1"
                  />
                )}
                {Array.isArray(setup2fa.recovery_codes) && (
                  <div className="grid grid-cols-2 gap-1 font-mono text-xs text-ink">
                    {setup2fa.recovery_codes.map((c) => (
                      <span key={c} className="rounded bg-surface px-2 py-1 border border-border">
                        {c}
                      </span>
                    ))}
                  </div>
                )}
                <div className="flex items-center gap-2">
                  <input
                    aria-label="6-digit authenticator code"
                    value={totpCode}
                    onChange={(e) => setTotpCode(e.target.value)}
                    placeholder="Enter 6-digit code"
                    className="min-h-[40px] rounded-input border border-border px-3 text-sm text-ink"
                    required
                  />
                  <button
                    type="submit"
                    className="min-h-[40px] rounded-button bg-primary px-4 text-xs font-semibold text-white hover:bg-primary-hover"
                  >
                    Verify &amp; Activate
                  </button>
                </div>
              </form>
            )}

            {totpEnabled && (
              <form onSubmit={handleDisable2fa} className="flex flex-wrap items-center gap-2">
                <input
                  type="password"
                  aria-label="Current password to disable 2FA"
                  value={disablePwd}
                  onChange={(e) => setDisablePwd(e.target.value)}
                  placeholder="Current password"
                  className="min-h-[40px] rounded-input border border-border px-3 text-sm text-ink"
                  required
                />
                <input
                  aria-label="Current 2FA code"
                  value={disableCode}
                  onChange={(e) => setDisableCode(e.target.value)}
                  placeholder="2FA code"
                  className="min-h-[40px] rounded-input border border-border px-3 text-sm text-ink"
                  required
                />
                <button
                  type="submit"
                  className="min-h-[40px] rounded-button border border-danger px-4 text-xs font-semibold text-danger hover:bg-danger/5"
                >
                  Disable 2FA
                </button>
              </form>
            )}
          </section>

          {/* Active Sessions */}
          <section className="rounded-card border border-border bg-surface p-6 shadow-card space-y-3">
            <h2 className="font-heading text-lg font-bold text-ink">Active Sessions</h2>
            {sessions.length === 0 ? (
              <p className="text-xs text-ink-2">No active sessions returned.</p>
            ) : (
              <div className="space-y-2">
                {sessions.map((s) => (
                  <div
                    key={s.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-input border border-border bg-bg-soft p-3 text-xs"
                  >
                    <div>
                      <p className="font-semibold text-ink">
                        {s.user_agent || "Browser session"} {s.is_current ? "(Current)" : ""}
                      </p>
                      <p className="text-ink-2">
                        Created {new Date(s.created_at).toLocaleString()}
                      </p>
                    </div>
                    {!s.revoked_at && (
                      <button
                        type="button"
                        onClick={() => handleRevokeSession(s.id)}
                        className="min-h-[34px] rounded-button border border-border bg-surface px-3 text-xs font-semibold text-ink hover:border-danger hover:text-danger"
                      >
                        Revoke
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Privacy Consents & Data Export */}
          <section className="rounded-card border border-border bg-surface p-6 shadow-card space-y-4">
            <h2 className="font-heading text-lg font-bold text-ink">
              Privacy Consents &amp; Data Export
            </h2>
            <div className="space-y-2">
              {CONSENT_TYPES.map((item) => {
                const checked = getConsentState(item.type);
                return (
                  <label
                    key={item.type}
                    className="flex items-center justify-between gap-3 rounded-input border border-border bg-bg-soft p-3 text-sm text-ink cursor-pointer"
                  >
                    <span>{item.label}</span>
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={(e) => handleToggleConsent(item.type, e.target.checked)}
                      className="h-4 w-4 accent-primary"
                    />
                  </label>
                );
              })}
            </div>

            <div className="flex flex-wrap items-center gap-2 pt-2">
              <button
                type="button"
                onClick={() => handleExport("json")}
                className="inline-flex min-h-[40px] items-center gap-1.5 rounded-button border border-primary bg-surface px-4 text-xs font-semibold text-primary hover:bg-bg-soft"
              >
                <Download className="h-4 w-4" aria-hidden="true" /> Export My Data (JSON)
              </button>
              <button
                type="button"
                onClick={() => handleExport("csv")}
                className="inline-flex min-h-[40px] items-center gap-1.5 rounded-button border border-border bg-surface px-4 text-xs font-semibold text-ink hover:border-primary"
              >
                <Download className="h-4 w-4" aria-hidden="true" /> Export My Data (CSV)
              </button>
            </div>
          </section>

          {/* Danger Zone: Hard Delete */}
          <form
            onSubmit={handleDeleteAccount}
            className="rounded-card border border-danger/40 bg-surface p-6 shadow-card space-y-3"
          >
            <div className="flex items-center gap-2 text-danger">
              <ShieldAlert className="h-5 w-5" aria-hidden="true" />
              <h2 className="font-heading text-lg font-bold">Danger Zone: Delete Account</h2>
            </div>
            <p className="text-xs text-ink-2">
              Permanently revokes connected OAuth tokens, deletes reports and snapshots, and removes
              your account. Type <strong>DELETE</strong> to confirm.
            </p>
            <div className="flex flex-wrap items-center gap-2">
              <input
                aria-label="Type DELETE to confirm account deletion"
                value={deleteConfirm}
                onChange={(e) => setDeleteConfirm(e.target.value)}
                placeholder="Type DELETE"
                className="min-h-[40px] rounded-input border border-border px-3 text-sm text-ink"
              />
              <button
                type="submit"
                disabled={deleteConfirm !== "DELETE"}
                className="inline-flex min-h-[40px] items-center gap-1.5 rounded-button bg-danger px-4 text-xs font-semibold text-white disabled:opacity-40"
              >
                <Trash2 className="h-4 w-4" aria-hidden="true" /> Permanently Delete Account
              </button>
            </div>
          </form>
        </div>
      )}
    </AppShell>
  );
}

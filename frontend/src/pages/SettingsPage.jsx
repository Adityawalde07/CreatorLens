import { Download, KeyRound, ShieldAlert, ShieldCheck, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import AppShell from "../components/AppShell";
import {
  Badge,
  Button,
  Card,
  ErrorState,
  IconTile,
  Input,
  LoadingSkeleton,
  Select,
  Toast,
  Toggle,
} from "../components/ui";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../lib/api";

const CONSENT_TYPES = [
  {
    type: "analytics_sync",
    label: "Sync analytics snapshots automatically",
    description: "Keeps your 28-day trends, findings, and heatmaps up to date.",
  },
  {
    type: "model_training",
    label: "Allow anonymized contribution to pooled beginner benchmarks",
    description: "Optional and off by default. Never exposes your identity or raw tokens.",
  },
];

export default function SettingsPage() {
  const { logout, refreshMe } = useAuth();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [displayName, setDisplayName] = useState("");
  const [niche, setNiche] = useState("");
  const [language, setLanguage] = useState("en");
  const [timezone, setTimezone] = useState("UTC");
  const [totpEnabled, setTotpEnabled] = useState(false);

  const [setup2fa, setSetup2fa] = useState(null);
  const [totpCode, setTotpCode] = useState("");
  const [disablePwd, setDisablePwd] = useState("");
  const [disableCode, setDisableCode] = useState("");

  const [sessions, setSessions] = useState([]);
  const [consents, setConsents] = useState([]);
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
          <Toast message={notice} onDismiss={() => setNotice("")} />

          {/* Profile */}
          <Card title="Creator Profile" subtitle="Personalize channel niche, timezone, and assistant language">
            <form onSubmit={handleSaveProfile} className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <Input
                  id="settings-name"
                  label="Display Name"
                  aria-label="Display Name"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                />
                <Input
                  id="settings-niche"
                  label="Primary Niche"
                  aria-label="Primary Niche"
                  value={niche}
                  onChange={(e) => setNiche(e.target.value)}
                  placeholder="e.g., Tech tutorials, cooking"
                />
                <Select
                  id="settings-lang"
                  label="Assistant & Brief Language"
                  aria-label="Language"
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                >
                  <option value="en">English</option>
                  <option value="hi">Hindi (हिन्दी)</option>
                  <option value="mr">Marathi (मराठी)</option>
                  <option value="hinglish">Hinglish</option>
                </Select>
                <Input
                  id="settings-tz"
                  label="Timezone"
                  aria-label="Timezone"
                  value={timezone}
                  onChange={(e) => setTimezone(e.target.value)}
                />
              </div>
              <Button type="submit">Save Profile</Button>
            </form>
          </Card>

          {/* Security & Privacy matching mockup #9 */}
          <Card
            title="Security & Privacy"
            subtitle="Your account and encrypted OAuth tokens are protected by TOTP & session controls"
            action={<IconTile icon={ShieldCheck} tone="primary" size="sm" />}
          >
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-button border border-border bg-bg-soft/75 p-4">
                <div className="flex items-center gap-3">
                  <IconTile icon={KeyRound} tone="primary" size="sm" />
                  <div>
                    <p className="text-sm font-bold text-ink">
                      Two-Factor Authentication (TOTP)
                    </p>
                    <p className="text-xs text-ink-2">
                      Adds a 6-digit authenticator verification step on sign-in.
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <Badge tone={totpEnabled ? "success" : "neutral"}>
                    {totpEnabled ? "Enabled" : "Disabled"}
                  </Badge>
                  {!totpEnabled && !setup2fa && (
                    <Button variant="outline" size="sm" onClick={handleStart2fa}>
                      Enable Two-Factor Authentication
                    </Button>
                  )}
                </div>
              </div>

              {setup2fa && (
                <form
                  onSubmit={handleVerify2fa}
                  className="space-y-3 rounded-button border border-border bg-bg-soft p-4"
                >
                  <p className="text-xs text-ink">
                    Scan this QR code with an authenticator app and save your one-time recovery
                    codes:
                  </p>
                  {setup2fa.qr_data_url && (
                    <img
                      src={setup2fa.qr_data_url}
                      alt="Two-factor authenticator QR code"
                      className="h-36 w-36 rounded-button border border-border bg-white p-1"
                    />
                  )}
                  {Array.isArray(setup2fa.recovery_codes) && (
                    <div className="grid grid-cols-2 gap-1.5 font-mono text-xs text-ink">
                      {setup2fa.recovery_codes.map((c) => (
                        <span
                          key={c}
                          className="rounded-input border border-border bg-surface px-2.5 py-1"
                        >
                          {c}
                        </span>
                      ))}
                    </div>
                  )}
                  <div className="flex flex-wrap items-center gap-2">
                    <input
                      aria-label="6-digit authenticator code"
                      value={totpCode}
                      onChange={(e) => setTotpCode(e.target.value)}
                      placeholder="Enter 6-digit code"
                      className="min-h-[42px] rounded-input border border-border bg-surface px-3 text-sm text-ink"
                      required
                    />
                    <Button type="submit" size="sm">
                      Verify &amp; Activate
                    </Button>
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
                    className="min-h-[42px] rounded-input border border-border bg-surface px-3 text-sm text-ink"
                    required
                  />
                  <input
                    aria-label="Current 2FA code"
                    value={disableCode}
                    onChange={(e) => setDisableCode(e.target.value)}
                    placeholder="2FA code"
                    className="min-h-[42px] rounded-input border border-border bg-surface px-3 text-sm text-ink"
                    required
                  />
                  <Button type="submit" variant="danger-outline" size="sm">
                    Disable 2FA
                  </Button>
                </form>
              )}

              {/* Consent Toggles matching mockup #9 */}
              <div className="space-y-2.5 pt-2">
                {CONSENT_TYPES.map((item) => (
                  <Toggle
                    key={item.type}
                    checked={getConsentState(item.type)}
                    onChange={(next) => handleToggleConsent(item.type, next)}
                    label={item.label}
                    description={item.description}
                  />
                ))}
              </div>

              {/* Download Data buttons */}
              <div className="flex flex-wrap items-center gap-2.5 pt-2">
                <Button variant="outline" size="sm" onClick={() => handleExport("json")}>
                  <Download className="h-3.5 w-3.5" aria-hidden="true" /> Export My Data (JSON)
                </Button>
                <Button variant="outline" size="sm" onClick={() => handleExport("csv")}>
                  <Download className="h-3.5 w-3.5" aria-hidden="true" /> Export My Data (CSV)
                </Button>
              </div>
            </div>
          </Card>

          {/* Active Sessions */}
          <Card title="Active Sessions" subtitle="Revoke unrecognized browser logins immediately">
            {sessions.length === 0 ? (
              <p className="text-xs text-ink-2">No active sessions returned.</p>
            ) : (
              <div className="space-y-2">
                {sessions.map((s) => (
                  <div
                    key={s.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-button border border-border bg-bg-soft/70 p-3.5 text-xs"
                  >
                    <div>
                      <p className="font-semibold text-ink">
                        {s.user_agent || "Browser session"}{" "}
                        {s.is_current && <Badge tone="primary">Current</Badge>}
                      </p>
                      <p className="mt-0.5 text-ink-2">
                        Created {new Date(s.created_at).toLocaleString()}
                      </p>
                    </div>
                    {!s.revoked_at && (
                      <Button
                        variant="danger-outline"
                        size="sm"
                        onClick={() => handleRevokeSession(s.id)}
                      >
                        Revoke
                      </Button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </Card>

          {/* Danger Zone: Hard Delete */}
          <section className="card-frosted rounded-card border-danger/35 p-6">
            <form onSubmit={handleDeleteAccount} className="space-y-3">
              <div className="flex items-center gap-2 text-danger">
                <ShieldAlert className="h-5 w-5" aria-hidden="true" />
                <h2 className="font-heading text-lg font-bold">Danger Zone: Delete Account</h2>
              </div>
              <p className="text-xs text-ink-2">
                Permanently revokes connected OAuth tokens, deletes reports and snapshots, and
                removes your account. Type <strong>DELETE</strong> to confirm.
              </p>
              <div className="flex flex-wrap items-center gap-2.5">
                <input
                  aria-label="Type DELETE to confirm account deletion"
                  value={deleteConfirm}
                  onChange={(e) => setDeleteConfirm(e.target.value)}
                  placeholder="Type DELETE"
                  className="min-h-[42px] rounded-input border border-border bg-surface px-3.5 text-sm text-ink"
                />
                <Button type="submit" variant="danger" disabled={deleteConfirm !== "DELETE"}>
                  <Trash2 className="h-4 w-4" aria-hidden="true" /> Permanently Delete Account
                </Button>
              </div>
            </form>
          </section>
        </div>
      )}
    </AppShell>
  );
}

import { CheckCircle2, Info, RefreshCw, Trash2, Upload, Youtube, Instagram } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import AppShell from "../components/AppShell";
import {
  DemoBadge,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  PermissionExpiredBanner,
} from "../components/ui/StateViews";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../lib/api";

export default function ConnectionsPage() {
  const { user } = useAuth();
  const [overview, setOverview] = useState(null);
  const [availability, setAvailability] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busyId, setBusyId] = useState(null);

  const [csvPlatform, setCsvPlatform] = useState("youtube");
  const [csvFile, setCsvFile] = useState(null);
  const [uploading, setUploading] = useState(false);

  const [disconnectModal, setDisconnectModal] = useState(null);

  const fetchAll = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [intRes, availRes] = await Promise.all([
        api.get("/integrations"),
        api.get("/integrations/availability"),
      ]);
      setOverview(intRes.data);
      setAvailability(availRes.data.platforms);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAll();
  }, [fetchAll]);

  const handleConnect = async (platform) => {
    setError("");
    setNotice("");
    setBusyId(`connect-${platform}`);
    try {
      const res = await api.get(`/integrations/${platform}/connect`);
      if (res.data.mode === "mock") {
        await api.get(`/integrations/${platform}/callback`, {
          params: { code: "mock_code", state: res.data.state },
        });
        setNotice(
          `Connected ${platform} in mock mode (labelled Demo data) and synced initial snapshots.`
        );
        await fetchAll();
      } else {
        window.location.assign(res.data.auth_url);
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  const handleSync = async (accountId) => {
    setError("");
    setNotice("");
    setBusyId(accountId);
    try {
      const res = await api.post(`/integrations/${accountId}/sync`);
      setNotice(`Synced channel (${res.data.provenance === "demo" ? "Demo data" : "Live API"}).`);
      await fetchAll();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  const handleDisconnect = async (accountId, deleteData) => {
    setError("");
    setNotice("");
    setBusyId(accountId);
    try {
      await api.delete(`/integrations/${accountId}`, {
        params: { delete_data: deleteData },
      });
      setDisconnectModal(null);
      setNotice(
        deleteData
          ? "Disconnected account and deleted synced channel data."
          : "Disconnected account and revoked tokens; existing snapshots kept."
      );
      await fetchAll();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  const handleCsvUpload = async (e) => {
    e.preventDefault();
    if (!csvFile) return;
    setUploading(true);
    setError("");
    setNotice("");
    try {
      const formData = new FormData();
      formData.append("platform", csvPlatform);
      formData.append("file", csvFile);
      const res = await api.post("/uploads/csv", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setNotice(`Imported ${res.data.rows_imported} rows from CSV (${res.data.platform}).`);
      setCsvFile(null);
      await fetchAll();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setUploading(false);
    }
  };

  const hasDemo = overview?.accounts?.some((a) => a.provenance === "demo");
  const expiredAccounts = (overview?.accounts || []).filter((a) => a.status === "expired");

  return (
    <AppShell
      title="Connected Platforms"
      subtitle="Connect via official OAuth or import Studio CSV exports"
      isDemo={hasDemo}
    >
      <div className="space-y-6">
        {!user?.email_verified_at && (
          <div className="rounded-card border border-warning/40 bg-bg-soft p-4 text-sm text-ink">
            Please verify your email address before connecting external platforms or uploading CSVs.
          </div>
        )}

        {expiredAccounts.map((acct) => (
          <PermissionExpiredBanner
            key={acct.id}
            platform={acct.platform}
            onReconnect={() => handleConnect(acct.platform)}
          />
        ))}

        {notice && (
          <div
            role="status"
            className="flex items-center gap-2 rounded-card border border-success/40 bg-success/5 p-4 text-sm text-success"
          >
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>{notice}</span>
          </div>
        )}

        {error && <ErrorState message={error} onRetry={fetchAll} />}

        {/* Connect platform cards */}
        <div className="grid gap-4 md:grid-cols-2">
          <div className="rounded-card border border-border bg-surface p-6 shadow-card">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Youtube className="h-6 w-6 text-danger" aria-hidden="true" />
                <div>
                  <h2 className="font-heading text-lg font-bold text-ink">YouTube</h2>
                  <p className="text-xs text-ink-2">
                    YouTube Data API v3 + YouTube Analytics (read-only)
                  </p>
                </div>
              </div>
              {overview?.mode === "mock" && <DemoBadge />}
            </div>
            <button
              type="button"
              disabled={!user?.email_verified_at || busyId === "connect-youtube"}
              onClick={() => handleConnect("youtube")}
              className="mt-4 min-h-[44px] w-full rounded-button bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-hover disabled:opacity-50"
            >
              {busyId === "connect-youtube" ? "Connecting…" : "Connect YouTube"}
            </button>
          </div>

          <div className="rounded-card border border-border bg-surface p-6 shadow-card">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Instagram className="h-6 w-6 text-primary" aria-hidden="true" />
                <div>
                  <h2 className="font-heading text-lg font-bold text-ink">Instagram</h2>
                  <p className="text-xs text-ink-2">
                    Professional accounts via Meta Graph API
                  </p>
                </div>
              </div>
              {!overview?.feature_instagram && (
                <span className="rounded-input border border-border bg-bg-soft px-2 py-0.5 text-xs font-medium text-ink-2">
                  Feature flag off
                </span>
              )}
            </div>
            <button
              type="button"
              disabled={
                !user?.email_verified_at ||
                !overview?.feature_instagram ||
                busyId === "connect-instagram"
              }
              onClick={() => handleConnect("instagram")}
              className="mt-4 min-h-[44px] w-full rounded-button border border-border bg-bg-soft px-4 py-2 text-sm font-semibold text-ink hover:border-primary disabled:opacity-50"
            >
              {overview?.feature_instagram
                ? "Connect Instagram"
                : "Pending Meta App Review"}
            </button>
          </div>
        </div>

        {/* Active connections list */}
        <section className="rounded-card border border-border bg-surface p-6 shadow-card">
          <h2 className="font-heading text-lg font-bold text-ink">Your Connections</h2>
          <div className="mt-4">
            {loading ? (
              <LoadingSkeleton rows={2} />
            ) : !overview?.accounts?.length ? (
              <EmptyState
                title="No platforms connected yet"
                description="Connect YouTube above (runs with clearly labelled Demo data in mock mode) or upload a CSV export below."
              />
            ) : (
              <div className="space-y-3">
                {overview.accounts.map((acct) => (
                  <div
                    key={acct.id}
                    className="flex flex-wrap items-center justify-between gap-4 rounded-input border border-border bg-bg-soft p-4"
                  >
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-heading text-base font-semibold capitalize text-ink">
                          {acct.platform}
                        </span>
                        {acct.provenance === "demo" && <DemoBadge />}
                        <span
                          className={`rounded-input px-2 py-0.5 text-xs font-semibold ${
                            acct.status === "active"
                              ? "bg-success/10 text-success"
                              : "bg-warning/10 text-warning"
                          }`}
                        >
                          {acct.status}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-ink-2">
                        {acct.channels.map((c) => `${c.title} (${c.handle})`).join(", ") ||
                          acct.external_id}
                      </p>
                      <p className="text-xs text-ink-2">
                        Last synced:{" "}
                        {acct.last_synced_at
                          ? new Date(acct.last_synced_at).toLocaleString()
                          : "Never"}
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        disabled={busyId === acct.id}
                        onClick={() => handleSync(acct.id)}
                        className="inline-flex min-h-[44px] items-center gap-1.5 rounded-button border border-border bg-surface px-3.5 py-2 text-xs font-semibold text-ink hover:border-primary"
                      >
                        <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                        {busyId === acct.id ? "Syncing…" : "Sync now"}
                      </button>
                      <button
                        type="button"
                        onClick={() => setDisconnectModal(acct)}
                        className="inline-flex min-h-[44px] items-center gap-1.5 rounded-button border border-danger/40 bg-surface px-3.5 py-2 text-xs font-semibold text-danger hover:bg-danger/5"
                      >
                        <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                        Disconnect
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </section>

        {/* CSV Upload fallback */}
        <section className="rounded-card border border-border bg-surface p-6 shadow-card">
          <h2 className="font-heading text-lg font-bold text-ink">CSV Analytics Import</h2>
          <p className="mt-1 text-xs text-ink-2">
            Fallback when API access or CTR is unavailable. Required columns:{" "}
            <code>title, published_at, views</code> (optional:{" "}
            <code>likes, comments, shares, ctr, avg_view_duration</code>).
          </p>
          <form onSubmit={handleCsvUpload} className="mt-4 flex flex-wrap items-end gap-3">
            <div>
              <label htmlFor="csv-platform" className="block text-xs font-medium text-ink">
                Platform
              </label>
              <select
                id="csv-platform"
                value={csvPlatform}
                onChange={(e) => setCsvPlatform(e.target.value)}
                className="mt-1 min-h-[44px] rounded-input border border-border bg-surface px-3 py-2 text-sm"
              >
                <option value="youtube">YouTube</option>
                <option value="instagram">Instagram</option>
              </select>
            </div>
            <div className="flex-1 min-w-[200px]">
              <label htmlFor="csv-file" className="block text-xs font-medium text-ink">
                CSV file (max 5 MB)
              </label>
              <input
                id="csv-file"
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
                className="mt-1 block w-full text-sm text-ink-2"
              />
            </div>
            <button
              type="submit"
              disabled={!csvFile || uploading || !user?.email_verified_at}
              className="inline-flex min-h-[44px] items-center gap-2 rounded-button bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-hover disabled:opacity-50"
            >
              <Upload className="h-4 w-4" aria-hidden="true" />
              {uploading ? "Importing…" : "Upload CSV"}
            </button>
          </form>
        </section>

        {/* Metric availability explainer */}
        {availability && (
          <section className="rounded-card border border-border bg-surface p-6 shadow-card">
            <div className="flex items-center gap-2">
              <Info className="h-5 w-5 text-primary" aria-hidden="true" />
              <h2 className="font-heading text-lg font-bold text-ink">
                Platform Metric Availability
              </h2>
            </div>
            <div className="mt-4 grid gap-4 md:grid-cols-2">
              {Object.entries(availability).map(([plat, metrics]) => (
                <div key={plat} className="rounded-input border border-border bg-bg-soft p-4">
                  <h3 className="font-heading text-sm font-bold capitalize text-ink">{plat}</h3>
                  <ul className="mt-2 space-y-2 text-xs">
                    {Object.entries(metrics).map(([name, info]) => (
                      <li key={name} className="flex items-start justify-between gap-2">
                        <div>
                          <span className="font-semibold text-ink">{name}: </span>
                          <span className="text-ink-2">{info.reason}</span>
                        </div>
                        <span
                          className={`shrink-0 rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                            info.available
                              ? "bg-success/10 text-success"
                              : "bg-warning/10 text-warning"
                          }`}
                        >
                          {info.available ? "Available" : "Unavailable"}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Disconnect confirmation modal */}
        {disconnectModal && (
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Disconnect account"
            className="fixed inset-0 z-50 flex items-center justify-center bg-ink/40 px-4"
          >
            <div className="w-full max-w-md rounded-card border border-border bg-surface p-6 shadow-popover">
              <h2 className="font-heading text-lg font-bold text-ink">
                Disconnect {disconnectModal.platform}?
              </h2>
              <p className="mt-2 text-sm text-ink-2">
                Your OAuth tokens will be revoked and deleted immediately. Choose whether to keep
                your historical analytics snapshots or delete all synced data.
              </p>
              <div className="mt-5 flex flex-col gap-2">
                <button
                  type="button"
                  onClick={() => handleDisconnect(disconnectModal.id, false)}
                  className="min-h-[44px] rounded-button border border-border bg-bg-soft px-4 py-2 text-sm font-semibold text-ink hover:border-primary"
                >
                  Disconnect & keep historical data
                </button>
                <button
                  type="button"
                  onClick={() => handleDisconnect(disconnectModal.id, true)}
                  className="min-h-[44px] rounded-button bg-danger px-4 py-2 text-sm font-semibold text-white"
                >
                  Disconnect & delete all synced data
                </button>
                <button
                  type="button"
                  onClick={() => setDisconnectModal(null)}
                  className="min-h-[44px] text-sm font-medium text-ink-2 hover:text-ink"
                >
                  Cancel
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}

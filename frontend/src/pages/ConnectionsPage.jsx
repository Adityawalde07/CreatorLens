import { Info, Instagram, RefreshCw, Trash2, Upload, Youtube } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import AppShell from "../components/AppShell";
import {
  Badge,
  Button,
  Card,
  DemoBadge,
  EmptyState,
  ErrorState,
  IconTile,
  LoadingSkeleton,
  Modal,
  PermissionExpiredBanner,
  Select,
  Toast,
} from "../components/ui";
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
          <div className="card-frosted rounded-card border-warning/40 bg-warning-soft/50 p-4 text-sm text-ink">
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

        <Toast message={notice} onDismiss={() => setNotice("")} />
        {error && <ErrorState message={error} onRetry={fetchAll} />}

        <div className="grid gap-4 md:grid-cols-2">
          <Card
            title="YouTube"
            subtitle="YouTube Data API v3 + YouTube Analytics (read-only)"
            action={
              <div className="flex items-center gap-2">
                {overview?.mode === "mock" && <DemoBadge />}
                <IconTile icon={Youtube} tone="danger" size="sm" />
              </div>
            }
          >
            <Button
              className="w-full"
              disabled={!user?.email_verified_at || busyId === "connect-youtube"}
              onClick={() => handleConnect("youtube")}
            >
              {busyId === "connect-youtube" ? "Connecting…" : "Connect YouTube"}
            </Button>
          </Card>

          <Card
            title="Instagram"
            subtitle="Professional accounts via Meta Graph API"
            action={
              <div className="flex items-center gap-2">
                {!overview?.feature_instagram && <Badge tone="neutral">Feature flag off</Badge>}
                <IconTile icon={Instagram} tone="primary" size="sm" />
              </div>
            }
          >
            <Button
              variant="outline"
              className="w-full"
              disabled={
                !user?.email_verified_at ||
                !overview?.feature_instagram ||
                busyId === "connect-instagram"
              }
              onClick={() => handleConnect("instagram")}
            >
              {overview?.feature_instagram ? "Connect Instagram" : "Pending Meta App Review"}
            </Button>
          </Card>
        </div>

        <Card title="Your Connections" subtitle="Sync fresh snapshots or revoke tokens at any time">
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
                  className="flex flex-wrap items-center justify-between gap-4 rounded-button border border-border bg-bg-soft/75 p-4"
                >
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-heading text-base font-bold capitalize text-ink">
                        {acct.platform}
                      </span>
                      {acct.provenance === "demo" && <DemoBadge />}
                      <Badge tone={acct.status === "active" ? "success" : "warning"}>
                        {acct.status}
                      </Badge>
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
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={busyId === acct.id}
                      onClick={() => handleSync(acct.id)}
                    >
                      <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                      {busyId === acct.id ? "Syncing…" : "Sync now"}
                    </Button>
                    <Button
                      variant="danger-outline"
                      size="sm"
                      onClick={() => setDisconnectModal(acct)}
                    >
                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                      Disconnect
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card
          title="CSV Analytics Import"
          subtitle="Fallback when API access or CTR is unavailable. Required columns: title, published_at, views."
        >
          <form onSubmit={handleCsvUpload} className="flex flex-wrap items-end gap-3">
            <div className="w-40">
              <Select
                id="csv-platform"
                label="Platform"
                value={csvPlatform}
                onChange={(e) => setCsvPlatform(e.target.value)}
              >
                <option value="youtube">YouTube</option>
                <option value="instagram">Instagram</option>
              </Select>
            </div>
            <div className="min-w-[200px] flex-1">
              <label htmlFor="csv-file" className="block space-y-1.5 text-xs font-medium text-ink">
                <span>CSV file (max 5 MB)</span>
                <input
                  id="csv-file"
                  type="file"
                  accept=".csv,text/csv"
                  onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
                  className="block w-full rounded-input border border-border bg-surface px-3 py-2 text-sm text-ink-2"
                />
              </label>
            </div>
            <Button type="submit" disabled={!csvFile || uploading || !user?.email_verified_at}>
              <Upload className="h-4 w-4" aria-hidden="true" />
              {uploading ? "Importing…" : "Upload CSV"}
            </Button>
          </form>
        </Card>

        {availability && (
          <Card
            title="Platform Metric Availability"
            subtitle="Clear explanations of which metrics each official API provides"
            action={<IconTile icon={Info} tone="primary" size="sm" />}
          >
            <div className="grid gap-4 md:grid-cols-2">
              {Object.entries(availability).map(([plat, metrics]) => (
                <div
                  key={plat}
                  className="rounded-button border border-border bg-bg-soft/75 p-4"
                >
                  <h3 className="font-heading text-sm font-bold capitalize text-ink">{plat}</h3>
                  <ul className="mt-2.5 space-y-2 text-xs">
                    {Object.entries(metrics).map(([name, info]) => (
                      <li key={name} className="flex items-start justify-between gap-2">
                        <div>
                          <span className="font-semibold text-ink">{name}: </span>
                          <span className="text-ink-2">{info.reason}</span>
                        </div>
                        <Badge tone={info.available ? "success" : "warning"}>
                          {info.available ? "Available" : "Unavailable"}
                        </Badge>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </Card>
        )}

        <Modal
          open={Boolean(disconnectModal)}
          onClose={() => setDisconnectModal(null)}
          title={disconnectModal ? `Disconnect ${disconnectModal.platform}?` : "Disconnect"}
        >
          <p className="text-sm text-ink-2">
            Your OAuth tokens will be revoked and deleted immediately. Choose whether to keep your
            historical analytics snapshots or delete all synced data.
          </p>
          <div className="mt-5 flex flex-col gap-2.5">
            <Button
              variant="outline"
              onClick={() => handleDisconnect(disconnectModal.id, false)}
            >
              Disconnect &amp; keep historical data
            </Button>
            <Button
              variant="danger"
              onClick={() => handleDisconnect(disconnectModal.id, true)}
            >
              Disconnect &amp; delete all synced data
            </Button>
            <Button variant="ghost" onClick={() => setDisconnectModal(null)}>
              Cancel
            </Button>
          </div>
        </Modal>
      </div>
    </AppShell>
  );
}

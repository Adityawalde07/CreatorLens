import {
  BarChart3,
  Check,
  Eye,
  FileText,
  MessageSquare,
  RefreshCw,
  Sparkles,
  Target,
  ThumbsUp,
  TrendingUp,
  Users,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import AppShell from "../components/AppShell";
import VideoDrilldownModal from "../components/dashboard/VideoDrilldownModal";
import {
  Badge,
  Button,
  Card,
  ChartCard,
  ConfidenceBadge,
  EmptyState,
  ErrorState,
  IconTile,
  LoadingSkeleton,
  PermissionExpiredBanner,
  ProgressRing,
  StatCard,
  Tabs,
  Toast,
  UnavailableMetricNotice,
} from "../components/ui";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../lib/api";

const QUICK_ACTIONS = [
  { to: "/analytics", label: "Run AI Analysis & Heatmaps", icon: BarChart3, tone: "primary" },
  { to: "/recommendations", label: "Get Grounded Content Ideas", icon: Sparkles, tone: "warning" },
  { to: "/assistant", label: "Ask AI Creator Assistant", icon: MessageSquare, tone: "accent" },
  { to: "/reports", label: "View Detailed Report & PDF", icon: FileText, tone: "success" },
];

const METRIC_SERIES_META = {
  views: { label: "Views", color: "#6D4AFF" },
  likes: { label: "Likes", color: "#3B82F6" },
  followers: { label: "Followers", color: "#168A5B" },
};

export default function DashboardPage() {
  const { profile } = useAuth();
  const navigate = useNavigate();

  const [days, setDays] = useState(28);
  const [granularity, setGranularity] = useState("daily");
  const [chartMetric, setChartMetric] = useState("views");
  const [contentTab, setContentTab] = useState("top");
  const [selectedChannelId, setSelectedChannelId] = useState("");

  const [integrations, setIntegrations] = useState(null);
  const [overview, setOverview] = useState(null);
  const [timeseries, setTimeseries] = useState(null);
  const [findingsData, setFindingsData] = useState(null);
  const [forecast, setForecast] = useState(null);
  const [goals, setGoals] = useState([]);
  const [brief, setBrief] = useState(null);

  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [loadingBrief, setLoadingBrief] = useState(false);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");
  const [activeVideo, setActiveVideo] = useState(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");
    const channelParam = selectedChannelId ? { channel_id: selectedChannelId } : {};
    try {
      const [ovRes, tsRes, fRes, intRes, fcRes, gRes] = await Promise.all([
        api.get("/analytics/overview", { params: { days, ...channelParam } }),
        api.get("/analytics/timeseries", {
          params: { granularity, days: Math.max(days, 28), ...channelParam },
        }),
        api.get("/findings", { params: channelParam }),
        api.get("/integrations").catch(() => ({ data: null })),
        api.get("/ml/forecast/subscribers", { params: channelParam }).catch(() => ({ data: null })),
        api.get("/goals").catch(() => ({ data: [] })),
      ]);
      setOverview(ovRes.data);
      setTimeseries(tsRes.data);
      setFindingsData(fRes.data);
      setIntegrations(intRes.data);
      setForecast(fcRes.data);
      setGoals(Array.isArray(gRes.data) ? gRes.data : []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [days, granularity, selectedChannelId]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const channel = overview?.channel;
  const current = overview?.current;
  const chartPoints = timeseries?.points || [];
  const allAccounts = integrations?.accounts || [];
  const channelOptions = allAccounts.flatMap((acct) =>
    (acct.channels || []).map((c) => ({ ...c, accountId: acct.id }))
  );
  const activeAccount = allAccounts.find((acct) =>
    (acct.channels || []).some((c) => c.id === channel?.id)
  );
  const expiredAccounts = allAccounts.filter((acct) => acct.status === "expired");

  const handleSyncNow = async () => {
    if (!activeAccount) return;
    setSyncing(true);
    setToast("");
    try {
      const res = await api.post(`/integrations/${activeAccount.id}/sync`);
      setToast(
        `Synced ${res.data.items_synced ?? "latest"} items (${
          res.data.provenance === "demo" ? "Demo data" : "Live API"
        }).`
      );
      await loadDashboard();
    } catch (err) {
      setError(getErrorMessage(err, "Sync failed."));
    } finally {
      setSyncing(false);
    }
  };

  const handleAddFindingToPlan = async (findingId) => {
    try {
      await api.patch(`/findings/${findingId}`, { status: "acknowledged" });
      setToast("Added finding to your active focus plan.");
      await loadDashboard();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleGenerateBrief = async () => {
    setLoadingBrief(true);
    try {
      const res = await api.get("/genai/weekly-brief", {
        params: { language: profile?.language || "en" },
      });
      setBrief(res.data);
    } catch (err) {
      setError(getErrorMessage(err, "Could not load weekly brief."));
    } finally {
      setLoadingBrief(false);
    }
  };

  const topBarControls = channel && (
    <div className="flex flex-wrap items-center gap-2">
      {channelOptions.length > 1 && (
        <select
          aria-label="Select channel"
          value={selectedChannelId || channel.id}
          onChange={(e) => setSelectedChannelId(e.target.value)}
          className="min-h-[40px] rounded-button border border-border bg-surface px-3 text-xs font-semibold text-ink shadow-card"
        >
          {channelOptions.map((c) => (
            <option key={c.id} value={c.id}>
              {c.title} ({c.platform})
            </option>
          ))}
        </select>
      )}
      <select
        id="period-select"
        aria-label="Period"
        value={days}
        onChange={(e) => setDays(Number(e.target.value))}
        className="min-h-[40px] rounded-button border border-border bg-surface px-3.5 text-xs font-semibold text-ink shadow-card focus:border-primary focus:outline-none"
      >
        <option value={7}>Last 7 Days</option>
        <option value={28}>Last 28 Days</option>
        <option value={90}>Last 90 Days</option>
      </select>
      {activeAccount && (
        <Button variant="outline" size="sm" disabled={syncing} onClick={handleSyncNow}>
          <RefreshCw className={`h-3.5 w-3.5 ${syncing ? "animate-spin" : ""}`} />
          {syncing ? "Syncing…" : "Sync now"}
        </Button>
      )}
      <Button
        variant="outline"
        size="sm"
        aria-label="Refresh dashboard"
        onClick={loadDashboard}
        className="h-[40px] w-[40px] px-0"
      >
        <RefreshCw className="h-4 w-4" />
      </Button>
    </div>
  );

  const seriesMeta = METRIC_SERIES_META[chartMetric] || METRIC_SERIES_META.views;
  const visibleContentList =
    contentTab === "worst" ? overview?.worst_content || [] : overview?.top_content || [];

  return (
    <AppShell
      title={`Welcome back, ${profile?.display_name || "Creator"}`}
      subtitle={
        channel
          ? `${channel.title} (${channel.handle}) · Last synced ${
              channel.last_synced_at
                ? new Date(channel.last_synced_at).toLocaleString()
                : "recently"
            }`
          : "Here is how your connected channel is performing"
      }
      isDemo={Boolean(overview?.is_demo)}
      topBarRight={topBarControls}
    >
      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState message={error} onRetry={loadDashboard} />
      ) : !channel ? (
        <EmptyState
          title="Connect a channel to see your dashboard"
          description="Connect YouTube in mock or live mode, or upload a CSV export to start analyzing your performance."
          actionLabel="Go to Connections"
          onAction={() => navigate("/connections")}
        />
      ) : (
        <div className="space-y-6">
          {expiredAccounts.map((acct) => (
            <PermissionExpiredBanner
              key={acct.id}
              platform={acct.platform}
              onReconnect={() => navigate("/connections")}
            />
          ))}

          <Toast message={toast} onDismiss={() => setToast("")} />

          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-ink-2">
            <span>{overview.platform_note}</span>
            <div className="flex flex-wrap items-center gap-2">
              {current.avg_ctr !== null ? (
                <Badge tone="neutral">Avg CTR: {(current.avg_ctr * 100).toFixed(1)}%</Badge>
              ) : (
                <UnavailableMetricNotice reason="CTR unavailable for this export/platform" />
              )}
              {current.avg_view_duration_s !== null && (
                <Badge tone="neutral">
                  Avg watch: {Math.round(current.avg_view_duration_s)}s
                </Badge>
              )}
              {(overview.format_split || []).map((s) => (
                <Badge key={s.kind_group} tone="primary">
                  {s.kind_group === "shorts" ? "Shorts" : "Long-form"} med:{" "}
                  {s.median_views.toLocaleString()}
                </Badge>
              ))}
            </div>
          </div>

          {/* Top 4 KPI StatCards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Period Views"
              value={current.views.toLocaleString()}
              deltaPct={overview.views_change_pct}
              subtext={overview.views_change_pct !== null ? `vs prior ${days}d` : "no prior window"}
              icon={Eye}
              tone="danger"
              definition="Total views on content published in this period."
              guidance="Compare against your own previous period."
            />
            <StatCard
              label="Likes"
              value={current.likes.toLocaleString()}
              subtext={`${current.uploads_count} uploads in period`}
              icon={ThumbsUp}
              tone="accent"
              definition="Total likes across uploads in the selected window."
              guidance="Higher likes per view suggest strong viewer resonance."
            />
            <StatCard
              label="Followers / Subscribers"
              value={channel.followers.toLocaleString()}
              subtext={`Lifetime views: ${channel.total_views.toLocaleString()}`}
              icon={Users}
              tone="primary"
              definition="Latest recorded audience count from your channel snapshot."
              guidance="Steady growth over weeks matters more than daily spikes."
            />
            <StatCard
              label="Engagement Rate"
              value={`${(current.engagement_rate * 100).toFixed(1)}%`}
              subtext={`Health Score: ${findingsData?.health_score?.total_score ?? "—"} / 100`}
              icon={TrendingUp}
              tone="success"
              definition="(Likes + Comments) divided by Views in this period."
              guidance="Higher is generally better; compare within the same format."
            />
          </div>

          {/* Chart + Health/Forecast + Quick Actions */}
          <div className="grid gap-6 lg:grid-cols-3">
            <ChartCard
              className="lg:col-span-2"
              title="Views Overview"
              subtitle="Switch metric or granularity across your synced snapshots"
              action={
                <div className="flex flex-wrap items-center gap-2">
                  <Tabs
                    ariaLabel="Chart metric"
                    value={chartMetric}
                    onChange={setChartMetric}
                    items={[
                      { value: "views", label: "Views" },
                      { value: "likes", label: "Likes" },
                      { value: "followers", label: "Followers" },
                    ]}
                  />
                  <select
                    aria-label="Chart granularity"
                    value={granularity}
                    onChange={(e) => setGranularity(e.target.value)}
                    className="min-h-[38px] rounded-input border border-border bg-surface px-2.5 text-xs font-semibold text-ink"
                  >
                    <option value="daily">Daily</option>
                    <option value="weekly">Weekly</option>
                  </select>
                </div>
              }
              summary={`Summary: ${chartPoints.length} ${granularity} data points shown; overall trend is ${overview.trend}.`}
            >
              <div className="h-64 w-full">
                {chartPoints.length > 0 ? (
                  <ResponsiveContainer width="100%" height={240} minWidth={200}>
                    <AreaChart data={chartPoints}>
                      <defs>
                        <linearGradient id="dashViewsFill" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor={seriesMeta.color} stopOpacity={0.28} />
                          <stop offset="95%" stopColor={seriesMeta.color} stopOpacity={0.02} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="4 4" stroke="#E6E1F5" vertical={false} />
                      <XAxis
                        dataKey="date"
                        tickFormatter={(d) => (typeof d === "string" && d.length >= 10 ? d.slice(5) : d)}
                        minTickGap={24}
                        tick={{ fontSize: 11, fill: "#5B5775" }}
                        axisLine={false}
                        tickLine={false}
                      />
                      <YAxis
                        tick={{ fontSize: 11, fill: "#5B5775" }}
                        axisLine={false}
                        tickLine={false}
                      />
                      <Tooltip
                        contentStyle={{
                          borderRadius: 12,
                          borderColor: "#E6E1F5",
                          boxShadow: "0 12px 32px rgba(31, 27, 58, 0.12)",
                          fontSize: 12,
                        }}
                      />
                      <Area
                        type="monotone"
                        dataKey={chartMetric}
                        name={seriesMeta.label}
                        stroke={seriesMeta.color}
                        strokeWidth={2.5}
                        fill="url(#dashViewsFill)"
                        dot={{ r: 3.5, fill: seriesMeta.color, strokeWidth: 0 }}
                        activeDot={{ r: 5 }}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="flex h-full items-center justify-center text-sm text-ink-2">
                    Not enough daily snapshots yet for a trend line.
                  </div>
                )}
              </div>
            </ChartCard>

            <div className="space-y-4">
              {/* Health + Forecast Card */}
              <Card
                title="Channel Health & Forecast"
                action={
                  <Link to="/analytics" className="text-xs font-semibold text-primary hover:underline">
                    Breakdown →
                  </Link>
                }
              >
                <div className="flex items-center gap-4">
                  <ProgressRing
                    score={findingsData?.health_score?.total_score || 0}
                    max={100}
                    label="Health"
                    size={96}
                  />
                  <div className="min-w-0 flex-1 space-y-1">
                    <p className="font-heading text-sm font-bold text-ink">
                      {findingsData?.health_score?.label || "Healthy"}
                    </p>
                    {forecast?.status === "ok" ? (
                      <p className="text-xs text-ink-2">
                        {forecast.horizon_days}d follower range:{" "}
                        <strong className="text-ink">
                          {forecast.low}–{forecast.high}
                        </strong>
                      </p>
                    ) : (
                      <p className="text-xs text-ink-2">
                        Forecast: {forecast?.needed || "Not enough history yet."}
                      </p>
                    )}
                  </div>
                </div>
              </Card>

              <Card title="Quick Actions">
                <div className="space-y-2">
                  {QUICK_ACTIONS.map(({ to, label, icon, tone }) => (
                    <Link
                      key={to}
                      to={to}
                      className="flex min-h-[46px] items-center gap-3 rounded-button border border-border bg-bg-soft/70 px-3 py-2 text-xs font-semibold text-ink transition hover:border-primary hover:bg-surface"
                    >
                      <IconTile icon={icon} tone={tone} size="sm" />
                      <span>{label}</span>
                    </Link>
                  ))}
                </div>
              </Card>
            </div>
          </div>

          {/* Weekly AI Brief + Goals Snapshot */}
          <div className="grid gap-6 lg:grid-cols-2">
            <Card
              title="Weekly AI Brief"
              subtitle="Plain-language summary of your last 7 days grounded in snapshots"
              action={
                <Button variant="outline" size="sm" disabled={loadingBrief} onClick={handleGenerateBrief}>
                  <Sparkles className="h-3.5 w-3.5" />
                  {loadingBrief ? "Summarizing…" : brief ? "Refresh Brief" : "Generate Weekly Brief"}
                </Button>
              }
            >
              {brief ? (
                <div className="space-y-2 rounded-button border border-border bg-bg-soft/75 p-4 text-sm text-ink">
                  <p>{brief.summary}</p>
                  <p className="text-xs italic text-ink-2">{brief.caveat}</p>
                </div>
              ) : (
                <p className="text-xs text-ink-2">
                  Click <strong>Generate Weekly Brief</strong> for a concise, tool-verified summary of
                  your past 7 days.
                </p>
              )}
            </Card>

            <Card
              title="Active Goals"
              action={
                <Link to="/growth" className="text-xs font-semibold text-primary hover:underline">
                  Manage goals →
                </Link>
              }
            >
              {goals.length === 0 ? (
                <div className="flex items-center gap-3 text-xs text-ink-2">
                  <IconTile icon={Target} tone="primary" size="sm" />
                  <span>
                    No goals configured yet. Set a views or subscriber target in Growth Tracking.
                  </span>
                </div>
              ) : (
                <div className="space-y-3">
                  {goals.slice(0, 2).map((g) => (
                    <div key={g.id} className="space-y-1.5">
                      <div className="flex justify-between text-xs font-semibold">
                        <span className="capitalize text-ink">{g.metric.replace("_", " ")}</span>
                        <span className="text-primary">
                          {g.current_value} / {g.target} ({g.progress_pct}%)
                        </span>
                      </div>
                      <div className="h-2 w-full overflow-hidden rounded-full border border-border bg-bg-soft">
                        <div
                          className="h-full rounded-full bg-primary transition-all"
                          style={{ width: `${Math.min(100, g.progress_pct || 0)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>

          {/* Actionable Top Opportunities + Interactive Content Drilldown */}
          <div className="grid gap-6 lg:grid-cols-2">
            <Card
              title="Top Opportunities"
              action={
                <Link to="/analytics" className="text-xs font-semibold text-primary hover:underline">
                  See all findings →
                </Link>
              }
            >
              <div className="space-y-3">
                {(findingsData?.findings || []).slice(0, 3).map((f) => (
                  <div
                    key={f.id}
                    className="rounded-button border border-border bg-bg-soft/65 p-4 space-y-2"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <p className="text-sm font-semibold text-ink">{f.problem}</p>
                      <ConfidenceBadge level={f.confidence} />
                    </div>
                    <p className="text-xs text-ink-2">{f.action}</p>
                    <div className="flex items-center justify-between gap-2 pt-1">
                      <span className="text-[11px] text-ink-2">
                        Monitor: <code>{f.monitor_metric}</code>
                      </span>
                      {f.status === "open" ? (
                        <Button size="sm" onClick={() => handleAddFindingToPlan(f.id)}>
                          Add to my plan
                        </Button>
                      ) : (
                        <Badge tone="success">
                          <Check className="h-3 w-3" /> In plan ({f.status})
                        </Badge>
                      )}
                    </div>
                  </div>
                ))}
                {(!findingsData?.findings || findingsData.findings.length === 0) && (
                  <p className="text-sm text-ink-2">
                    No active weakness flags right now. Keep monitoring your metrics.
                  </p>
                )}
              </div>
            </Card>

            <Card
              title="Content Performance"
              subtitle="Click any video to inspect its audience retention curve & expected range"
              action={
                <Tabs
                  ariaLabel="Content list filter"
                  value={contentTab}
                  onChange={setContentTab}
                  items={[
                    { value: "top", label: "Top Performing" },
                    { value: "worst", label: "Needs Attention" },
                  ]}
                />
              }
            >
              <div className="space-y-2.5">
                {visibleContentList.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setActiveVideo(item)}
                    className="flex w-full items-center justify-between gap-3 rounded-button border border-border bg-surface px-4 py-3 text-left transition hover:border-primary hover:bg-bg-soft/50"
                  >
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-semibold text-ink">{item.title}</p>
                      <p className="text-xs capitalize text-ink-2">
                        {item.kind} · Click to inspect retention
                      </p>
                    </div>
                    <div className="shrink-0 text-right">
                      <p className="text-sm font-bold text-ink">
                        {item.views.toLocaleString()} views
                      </p>
                      {item.ctr !== null && (
                        <p className="text-xs text-ink-2">CTR {(item.ctr * 100).toFixed(1)}%</p>
                      )}
                    </div>
                  </button>
                ))}
                {visibleContentList.length === 0 && (
                  <p className="text-xs text-ink-2">No content items in this list yet.</p>
                )}
              </div>
            </Card>
          </div>
        </div>
      )}

      <VideoDrilldownModal
        contentId={activeVideo?.id}
        initialTitle={activeVideo?.title}
        onClose={() => setActiveVideo(null)}
      />
    </AppShell>
  );
}

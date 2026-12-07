import {
  BarChart3,
  FileText,
  MessageSquare,
  RefreshCw,
  Sparkles,
  ThumbsUp,
  TrendingUp,
  Users,
  Eye,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import AppShell from "../components/AppShell";
import {
  ConfidenceBadge,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  MetricTooltip,
} from "../components/ui/StateViews";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../lib/api";

export default function DashboardPage() {
  const { profile } = useAuth();
  const navigate = useNavigate();

  const [days, setDays] = useState(28);
  const [overview, setOverview] = useState(null);
  const [timeseries, setTimeseries] = useState(null);
  const [findingsData, setFindingsData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [ovRes, tsRes, fRes] = await Promise.all([
        api.get(`/analytics/overview?days=${days}`),
        api.get(`/analytics/timeseries?granularity=daily&days=${Math.max(days, 28)}`),
        api.get("/findings"),
      ]);
      setOverview(ovRes.data);
      setTimeseries(tsRes.data);
      setFindingsData(fRes.data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [days]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const channel = overview?.channel;
  const current = overview?.current;
  const chartPoints = timeseries?.points || [];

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
          {/* Period filter bar */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-xs text-ink-2">{overview.platform_note}</p>
            <div className="flex items-center gap-2">
              <label htmlFor="period-select" className="text-xs font-medium text-ink-2">
                Period:
              </label>
              <select
                id="period-select"
                value={days}
                onChange={(e) => setDays(Number(e.target.value))}
                className="min-h-[40px] rounded-input border border-border bg-surface px-3 py-1.5 text-sm font-medium text-ink"
              >
                <option value={7}>Last 7 Days</option>
                <option value={28}>Last 28 Days</option>
                <option value={90}>Last 90 Days</option>
              </select>
              <button
                type="button"
                aria-label="Refresh dashboard"
                onClick={loadDashboard}
                className="flex h-10 w-10 items-center justify-center rounded-input border border-border bg-surface text-ink-2 hover:border-primary hover:text-primary"
              >
                <RefreshCw className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* Top 4 KPI cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-card border border-border bg-surface p-5 shadow-card">
              <div className="flex items-center justify-between text-ink-2">
                <span className="text-xs font-medium">
                  <MetricTooltip
                    label="Period Views"
                    definition="Total views on content published in this period."
                    guidance="Compare against your own previous period."
                  />
                </span>
                <Eye className="h-4 w-4 text-primary" aria-hidden="true" />
              </div>
              <p className="mt-2 font-heading text-2xl font-bold text-ink">
                {current.views.toLocaleString()}
              </p>
              <p className="mt-1 text-xs text-ink-2">
                {overview.views_change_pct !== null
                  ? `${overview.views_change_pct >= 0 ? "+" : ""}${overview.views_change_pct}% vs prior ${days}d`
                  : "No prior window yet"}
              </p>
            </div>

            <div className="rounded-card border border-border bg-surface p-5 shadow-card">
              <div className="flex items-center justify-between text-ink-2">
                <span className="text-xs font-medium">
                  <MetricTooltip
                    label="Likes"
                    definition="Total likes across uploads in the selected window."
                    guidance="Higher likes per view suggest strong viewer resonance."
                  />
                </span>
                <ThumbsUp className="h-4 w-4 text-accent" aria-hidden="true" />
              </div>
              <p className="mt-2 font-heading text-2xl font-bold text-ink">
                {current.likes.toLocaleString()}
              </p>
              <p className="mt-1 text-xs text-ink-2">{current.uploads_count} uploads in period</p>
            </div>

            <div className="rounded-card border border-border bg-surface p-5 shadow-card">
              <div className="flex items-center justify-between text-ink-2">
                <span className="text-xs font-medium">
                  <MetricTooltip
                    label="Followers / Subscribers"
                    definition="Latest recorded audience count from your channel snapshot."
                    guidance="Steady growth over weeks matters more than daily spikes."
                  />
                </span>
                <Users className="h-4 w-4 text-primary" aria-hidden="true" />
              </div>
              <p className="mt-2 font-heading text-2xl font-bold text-ink">
                {channel.followers.toLocaleString()}
              </p>
              <p className="mt-1 text-xs text-ink-2">
                Lifetime views: {channel.total_views.toLocaleString()}
              </p>
            </div>

            <div className="rounded-card border border-border bg-surface p-5 shadow-card">
              <div className="flex items-center justify-between text-ink-2">
                <span className="text-xs font-medium">
                  <MetricTooltip
                    label="Engagement Rate"
                    definition="(Likes + Comments) divided by Views in this period."
                    guidance="Higher is generally better; compare within the same format."
                  />
                </span>
                <TrendingUp className="h-4 w-4 text-success" aria-hidden="true" />
              </div>
              <p className="mt-2 font-heading text-2xl font-bold text-ink">
                {(current.engagement_rate * 100).toFixed(1)}%
              </p>
              <p className="mt-1 text-xs text-ink-2">
                Health Score: {findingsData?.health_score?.total_score ?? "—"} / 100
              </p>
            </div>
          </div>

          {/* Chart + Quick Actions */}
          <div className="grid gap-6 lg:grid-cols-3">
            <section className="rounded-card border border-border bg-surface p-5 shadow-card lg:col-span-2">
              <h2 className="font-heading text-lg font-bold text-ink">Views Overview</h2>
              <p className="text-xs text-ink-2">Daily recorded views across your recent window</p>
              <div className="mt-4 h-64 w-full">
                {chartPoints.length > 0 ? (
                  <ResponsiveContainer width="100%" height={240} minWidth={200}>
                    <LineChart data={chartPoints}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E6E1F5" />
                      <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#5B5775" }} />
                      <YAxis tick={{ fontSize: 11, fill: "#5B5775" }} />
                      <Tooltip />
                      <Line
                        type="monotone"
                        dataKey="views"
                        name="Views"
                        stroke="#6D4AFF"
                        strokeWidth={2.5}
                        dot={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="flex h-full items-center justify-center text-sm text-ink-2">
                    Not enough daily snapshots yet for a trend line.
                  </div>
                )}
              </div>
              <p className="mt-2 text-xs text-ink-2">
                Summary: {chartPoints.length} data points shown; overall trend is{" "}
                <strong className="text-ink">{overview.trend}</strong>.
              </p>
            </section>

            <section className="rounded-card border border-border bg-surface p-5 shadow-card">
              <h2 className="font-heading text-lg font-bold text-ink">Quick Actions</h2>
              <div className="mt-4 space-y-2.5">
                <Link
                  to="/analytics"
                  className="flex min-h-[44px] items-center gap-3 rounded-button border border-border bg-bg-soft px-4 py-2.5 text-sm font-medium text-ink hover:border-primary"
                >
                  <BarChart3 className="h-4 w-4 text-primary" aria-hidden="true" />
                  <span>Inspect AI Findings & Heatmaps</span>
                </Link>
                <Link
                  to="/recommendations"
                  className="flex min-h-[44px] items-center gap-3 rounded-button border border-border bg-bg-soft px-4 py-2.5 text-sm font-medium text-ink hover:border-primary"
                >
                  <Sparkles className="h-4 w-4 text-primary" aria-hidden="true" />
                  <span>Get Grounded Content Ideas</span>
                </Link>
                <Link
                  to="/assistant"
                  className="flex min-h-[44px] items-center gap-3 rounded-button border border-border bg-bg-soft px-4 py-2.5 text-sm font-medium text-ink hover:border-primary"
                >
                  <MessageSquare className="h-4 w-4 text-primary" aria-hidden="true" />
                  <span>Ask AI Creator Assistant</span>
                </Link>
                <Link
                  to="/reports"
                  className="flex min-h-[44px] items-center gap-3 rounded-button border border-border bg-bg-soft px-4 py-2.5 text-sm font-medium text-ink hover:border-primary"
                >
                  <FileText className="h-4 w-4 text-primary" aria-hidden="true" />
                  <span>View Growth Report & PDF</span>
                </Link>
              </div>
            </section>
          </div>

          {/* Top 3 Findings + Top Content */}
          <div className="grid gap-6 lg:grid-cols-2">
            <section className="rounded-card border border-border bg-surface p-5 shadow-card">
              <div className="flex items-center justify-between">
                <h2 className="font-heading text-lg font-bold text-ink">Top Opportunities</h2>
                <Link to="/analytics" className="text-xs font-semibold text-primary hover:underline">
                  See all findings →
                </Link>
              </div>
              <div className="mt-4 space-y-3">
                {(findingsData?.findings || []).slice(0, 3).map((f) => (
                  <div
                    key={f.id}
                    className="rounded-input border border-border bg-bg-soft p-3.5"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <p className="text-sm font-semibold text-ink">{f.problem}</p>
                      <ConfidenceBadge level={f.confidence} />
                    </div>
                    <p className="mt-1 text-xs text-ink-2">{f.action}</p>
                  </div>
                ))}
                {(!findingsData?.findings || findingsData.findings.length === 0) && (
                  <p className="text-sm text-ink-2">
                    No active weakness flags right now. Keep monitoring your metrics.
                  </p>
                )}
              </div>
            </section>

            <section className="rounded-card border border-border bg-surface p-5 shadow-card">
              <h2 className="font-heading text-lg font-bold text-ink">Top Performing Content</h2>
              <div className="mt-4 space-y-2.5">
                {overview.top_content.map((item) => (
                  <div
                    key={item.id}
                    className="flex items-center justify-between gap-3 rounded-input border border-border px-3.5 py-2.5"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-ink">{item.title}</p>
                      <p className="text-xs capitalize text-ink-2">{item.kind}</p>
                    </div>
                    <div className="shrink-0 text-right">
                      <p className="text-sm font-bold text-ink">
                        {item.views.toLocaleString()} views
                      </p>
                      {item.ctr !== null && (
                        <p className="text-xs text-ink-2">CTR {(item.ctr * 100).toFixed(1)}%</p>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          </div>
        </div>
      )}
    </AppShell>
  );
}

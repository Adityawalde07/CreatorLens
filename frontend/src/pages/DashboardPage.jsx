import {
  BarChart3,
  Eye,
  FileText,
  MessageSquare,
  RefreshCw,
  Sparkles,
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
import {
  Button,
  Card,
  ChartCard,
  ConfidenceBadge,
  EmptyState,
  ErrorState,
  IconTile,
  LoadingSkeleton,
  StatCard,
} from "../components/ui";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../lib/api";

const QUICK_ACTIONS = [
  {
    to: "/analytics",
    label: "Run AI Analysis & Heatmaps",
    icon: BarChart3,
    tone: "primary",
  },
  {
    to: "/recommendations",
    label: "Get Grounded Content Ideas",
    icon: Sparkles,
    tone: "warning",
  },
  {
    to: "/assistant",
    label: "Ask AI Creator Assistant",
    icon: MessageSquare,
    tone: "accent",
  },
  {
    to: "/reports",
    label: "View Detailed Report & PDF",
    icon: FileText,
    tone: "success",
  },
];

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

  const periodSelector = channel && (
    <div className="flex items-center gap-2">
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
      topBarRight={periodSelector}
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
          <p className="text-xs text-ink-2">{overview.platform_note}</p>

          {/* 4 KPI StatCards matching mockup #4 */}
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

          {/* Chart + Quick Actions matching mockup #4 */}
          <div className="grid gap-6 lg:grid-cols-3">
            <ChartCard
              className="lg:col-span-2"
              title="Views Overview"
              subtitle="Daily recorded views across your recent window"
              summary={`Summary: ${chartPoints.length} data points shown; overall trend is ${overview.trend}.`}
            >
              <div className="h-64 w-full">
                {chartPoints.length > 0 ? (
                  <ResponsiveContainer width="100%" height={240} minWidth={200}>
                    <AreaChart data={chartPoints}>
                      <defs>
                        <linearGradient id="dashViewsFill" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#6D4AFF" stopOpacity={0.28} />
                          <stop offset="95%" stopColor="#6D4AFF" stopOpacity={0.02} />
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
                        dataKey="views"
                        name="Views"
                        stroke="#6D4AFF"
                        strokeWidth={2.5}
                        fill="url(#dashViewsFill)"
                        dot={{ r: 3.5, fill: "#6D4AFF", strokeWidth: 0 }}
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

            <Card title="Quick Actions" subtitle="Jump straight into your workflow">
              <div className="space-y-2.5">
                {QUICK_ACTIONS.map(({ to, label, icon, tone }) => (
                  <Link
                    key={to}
                    to={to}
                    className="flex min-h-[50px] items-center gap-3 rounded-button border border-border bg-bg-soft/70 px-3.5 py-2 text-sm font-semibold text-ink transition hover:border-primary hover:bg-surface"
                  >
                    <IconTile icon={icon} tone={tone} size="sm" />
                    <span>{label}</span>
                  </Link>
                ))}
              </div>
            </Card>
          </div>

          {/* Top Findings + Top Content */}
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
                    className="rounded-button border border-border bg-bg-soft/65 p-4"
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
            </Card>

            <Card title="Top Performing Content">
              <div className="space-y-2.5">
                {overview.top_content.map((item) => (
                  <div
                    key={item.id}
                    className="flex items-center justify-between gap-3 rounded-button border border-border bg-surface px-4 py-3"
                  >
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-semibold text-ink">{item.title}</p>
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
            </Card>
          </div>
        </div>
      )}
    </AppShell>
  );
}

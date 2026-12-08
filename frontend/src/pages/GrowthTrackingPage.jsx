import { RefreshCw, Target, Trash2, TrendingUp, Trophy } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import AppShell from "../components/AppShell";
import {
  Badge,
  Button,
  Card,
  ChartCard,
  EmptyState,
  ErrorState,
  IconTile,
  LoadingSkeleton,
  Toast,
} from "../components/ui";
import api, { getErrorMessage } from "../lib/api";

const METRIC_LABELS = {
  views: "28-Day Views",
  followers: "Followers / Subscribers",
  engagement_rate: "Engagement Rate (%)",
};

export default function GrowthTrackingPage() {
  const [goals, setGoals] = useState([]);
  const [recs, setRecs] = useState([]);
  const [timeseries, setTimeseries] = useState([]);
  const [overview, setOverview] = useState(null);
  const [outcomes, setOutcomes] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionMsg, setActionMsg] = useState("");

  const [metric, setMetric] = useState("views");
  const [target, setTarget] = useState("10000");
  const [savingGoal, setSavingGoal] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [gRes, rRes, tsRes, ovRes] = await Promise.all([
        api.get("/goals"),
        api.get("/recommendations"),
        api.get("/analytics/timeseries?granularity=daily&days=28").catch(() => ({ data: { points: [] } })),
        api.get("/analytics/overview?days=28").catch(() => ({ data: null })),
      ]);
      setGoals(gRes.data || []);
      setRecs(rRes.data || []);
      setTimeseries(tsRes.data?.points || []);
      setOverview(ovRes.data);
    } catch (err) {
      setError(getErrorMessage(err, "Could not load growth tracking data."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleCreateGoal = async (e) => {
    e.preventDefault();
    const numericTarget = Number(target);
    if (!numericTarget || numericTarget <= 0) return;
    setSavingGoal(true);
    setActionMsg("");
    try {
      const res = await api.post("/goals", { metric, target: numericTarget });
      setGoals((prev) => [res.data, ...prev]);
      setActionMsg("Goal added.");
    } catch (err) {
      setError(getErrorMessage(err, "Failed to save goal."));
    } finally {
      setSavingGoal(false);
    }
  };

  const handleDeleteGoal = async (goalId) => {
    try {
      await api.delete(`/goals/${goalId}`);
      setGoals((prev) => prev.filter((g) => g.id !== goalId));
    } catch (err) {
      setError(getErrorMessage(err, "Failed to delete goal."));
    }
  };

  const handleStatusChange = async (recId, status) => {
    try {
      const res = await api.patch(`/recommendations/${recId}`, { status });
      setRecs((prev) => prev.map((r) => (r.id === recId ? res.data : r)));
      setActionMsg(`Recommendation marked as ${res.data.status}.`);
    } catch (err) {
      setError(getErrorMessage(err, "Failed to update recommendation."));
    }
  };

  const handleMeasure = async (recId) => {
    try {
      const res = await api.post(`/recommendations/${recId}/measure`);
      setOutcomes((prev) => ({ ...prev, [recId]: res.data }));
    } catch (err) {
      setError(getErrorMessage(err, "Failed to compute observed outcome."));
    }
  };

  const trackedRecs = recs.filter((r) => r.status !== "rejected");
  const primaryGoal = goals[0];
  const viewsShift = overview?.views_change_pct;

  return (
    <AppShell
      title="Growth Tracking"
      subtitle="Monitor goal progress and measure observed changes after you act on advice"
      isDemo={Boolean(overview?.is_demo)}
    >
      {loading && <LoadingSkeleton rows={4} />}
      {!loading && error && <ErrorState message={error} onRetry={loadData} />}

      {!loading && !error && (
        <div className="space-y-6">
          <Toast message={actionMsg} onDismiss={() => setActionMsg("")} />

          {/* Growth Trajectory + Observed Change + Goal Highlight matching mockup #8 */}
          <div className="grid gap-6 lg:grid-cols-3">
            <ChartCard
              className="lg:col-span-2"
              title="Your Growth Report"
              subtitle="Views and audience likes trajectory over recent uploads"
              summary={`Shows ${timeseries.length} recorded days across views and likes.`}
            >
              <div className="h-60 w-full">
                {timeseries.length > 0 ? (
                  <ResponsiveContainer width="100%" height={230} minWidth={200}>
                    <AreaChart data={timeseries}>
                      <defs>
                        <linearGradient id="gtViewsFill" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.22} />
                          <stop offset="95%" stopColor="#3B82F6" stopOpacity={0.01} />
                        </linearGradient>
                        <linearGradient id="gtLikesFill" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#6D4AFF" stopOpacity={0.25} />
                          <stop offset="95%" stopColor="#6D4AFF" stopOpacity={0.01} />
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
                      <YAxis tick={{ fontSize: 11, fill: "#5B5775" }} axisLine={false} tickLine={false} />
                      <Tooltip />
                      <Legend wrapperStyle={{ fontSize: 12 }} />
                      <Area type="monotone" dataKey="views" name="Views" stroke="#3B82F6" strokeWidth={2.5} fill="url(#gtViewsFill)" dot={{ r: 3 }} />
                      <Area type="monotone" dataKey="likes" name="Likes" stroke="#6D4AFF" strokeWidth={2.5} fill="url(#gtLikesFill)" dot={{ r: 3 }} />
                    </AreaChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="flex h-full items-center justify-center text-sm text-ink-2">
                    Sync a channel to populate your multi-series growth chart.
                  </div>
                )}
              </div>
            </ChartCard>

            <div className="space-y-4">
              <div className="card-frosted rounded-card p-5 text-center">
                <Badge tone={viewsShift >= 0 ? "success" : "warning"}>Observed change</Badge>
                <p
                  className={`mt-2 font-heading text-3xl font-extrabold ${
                    viewsShift === null || viewsShift === undefined
                      ? "text-ink"
                      : viewsShift >= 0
                        ? "text-success"
                        : "text-warning"
                  }`}
                >
                  {viewsShift !== null && viewsShift !== undefined
                    ? `${viewsShift >= 0 ? "+" : ""}${viewsShift}%`
                    : "Not enough data"}
                </p>
                <p className="mt-1 text-xs text-ink-2">
                  28-day views shift vs prior baseline (observed change, does not prove cause).
                </p>
              </div>

              <div className="card-frosted rounded-card bg-gradient-to-br from-primary-soft/75 to-surface p-5 text-center">
                <div className="mx-auto mb-2 flex justify-center">
                  <IconTile icon={Trophy} tone="warning" />
                </div>
                <p className="font-heading text-sm font-bold text-ink">
                  {primaryGoal
                    ? `${METRIC_LABELS[primaryGoal.metric] || primaryGoal.metric}: ${primaryGoal.target.toLocaleString()}`
                    : "Set a Channel Milestone"}
                </p>
                <p className="mt-0.5 text-xs text-ink-2">
                  {primaryGoal
                    ? `${primaryGoal.progress_pct}% complete (${primaryGoal.current_value} current)`
                    : "Add a realistic goal below to track progress"}
                </p>
              </div>
            </div>
          </div>

          {/* Creator Goals */}
          <Card
            title="Creator Goals"
            subtitle="Set realistic milestones computed directly from your synced channel metrics."
            action={
              <form onSubmit={handleCreateGoal} className="flex flex-wrap items-center gap-2">
                <select
                  aria-label="Goal metric"
                  value={metric}
                  onChange={(e) => setMetric(e.target.value)}
                  className="min-h-[40px] rounded-input border border-border bg-surface px-3 text-xs font-semibold text-ink"
                >
                  <option value="views">28-Day Views</option>
                  <option value="followers">Followers / Subscribers</option>
                  <option value="engagement_rate">Engagement Rate (%)</option>
                </select>
                <input
                  aria-label="Goal target"
                  type="number"
                  step="any"
                  min="1"
                  value={target}
                  onChange={(e) => setTarget(e.target.value)}
                  className="min-h-[40px] w-28 rounded-input border border-border bg-surface px-3 text-sm text-ink"
                  placeholder="Target"
                />
                <Button type="submit" size="sm" disabled={savingGoal} className="min-h-[40px]">
                  <Target className="h-3.5 w-3.5" /> Add Goal
                </Button>
              </form>
            }
          >
            {goals.length === 0 ? (
              <EmptyState
                title="No goals yet"
                description="Add a view, subscriber, or engagement goal above to track progress automatically."
              />
            ) : (
              <div className="grid gap-4 md:grid-cols-2">
                {goals.map((g) => (
                  <div
                    key={g.id}
                    className="rounded-button border border-border bg-bg-soft/75 p-4 space-y-2.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-bold text-ink">
                        {METRIC_LABELS[g.metric] || g.metric}
                      </span>
                      <button
                        type="button"
                        aria-label={`Delete goal ${g.metric}`}
                        onClick={() => handleDeleteGoal(g.id)}
                        className="rounded-input p-1.5 text-ink-2 hover:bg-surface hover:text-danger"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                    <div className="flex items-baseline justify-between text-xs text-ink-2">
                      <span>
                        Current: <strong className="text-ink">{g.current_value}</strong> /{" "}
                        {g.target}
                      </span>
                      <span className="font-bold text-primary">{g.progress_pct}%</span>
                    </div>
                    <div className="h-2.5 w-full overflow-hidden rounded-full border border-border bg-surface">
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

          {/* Recommendation Outcomes Section */}
          <Card
            title="Recommendation Outcomes & Observed Changes"
            subtitle="Before/after results compare uploads against your prior baseline and include a causal caveat."
            action={<IconTile icon={TrendingUp} tone="primary" size="sm" />}
          >
            {trackedRecs.length === 0 ? (
              <EmptyState
                title="No recommendations tracked yet"
                description="Generate and accept advice on the Recommendations page to track its observed impact here."
              />
            ) : (
              <div className="space-y-3">
                {trackedRecs.map((rec) => {
                  const outcome = outcomes[rec.id];
                  return (
                    <div
                      key={rec.id}
                      className="rounded-button border border-border bg-bg-soft/70 p-4 space-y-2.5"
                    >
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="max-w-2xl space-y-1.5">
                          <div className="flex items-center gap-2">
                            <Badge tone="primary" className="uppercase">
                              {rec.kind}
                            </Badge>
                            <Badge tone="neutral">Status: {rec.status}</Badge>
                          </div>
                          <p className="text-sm font-semibold text-ink">{rec.text}</p>
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                          {(rec.status === "new" || rec.status === "suggested") && (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleStatusChange(rec.id, "accepted")}
                            >
                              Accept
                            </Button>
                          )}
                          {(rec.status === "new" ||
                            rec.status === "suggested" ||
                            rec.status === "accepted") && (
                            <Button size="sm" onClick={() => handleStatusChange(rec.id, "done")}>
                              Mark Done &amp; Measure
                            </Button>
                          )}
                          {(rec.status === "done" || rec.status === "measuring") && (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleMeasure(rec.id)}
                            >
                              <RefreshCw className="h-3.5 w-3.5" /> Check Outcome
                            </Button>
                          )}
                        </div>
                      </div>

                      {outcome && (
                        <div className="rounded-button border border-border bg-surface p-3.5 text-xs space-y-1">
                          <p className="font-bold text-ink">
                            Outcome status: {outcome.status}
                          </p>
                          {outcome.delta && (
                            <p className="text-ink">
                              <strong>{outcome.delta.label}:</strong>{" "}
                              {outcome.delta.observed_views_change_pct}% views,{" "}
                              {outcome.delta.observed_engagement_change_pct}% engagement vs prior
                              baseline ({outcome.delta.control_median_views} median views).
                            </p>
                          )}
                          {outcome.message && <p className="text-ink-2">{outcome.message}</p>}
                          {outcome.caveat && <p className="italic text-ink-2">{outcome.caveat}</p>}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </Card>
        </div>
      )}
    </AppShell>
  );
}

import { Plus, RefreshCw, Trash2, TrendingUp } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import AppShell from "../components/AppShell";
import { EmptyState, ErrorState, LoadingSkeleton } from "../components/ui/StateViews";
import api, { getErrorMessage } from "../lib/api";

const METRIC_LABELS = {
  views: "28-Day Views",
  followers: "Followers / Subscribers",
  engagement_rate: "Engagement Rate (%)",
};

export default function GrowthTrackingPage() {
  const [goals, setGoals] = useState([]);
  const [recs, setRecs] = useState([]);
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
      const [gRes, rRes] = await Promise.all([api.get("/goals"), api.get("/recommendations")]);
      setGoals(gRes.data || []);
      setRecs(rRes.data || []);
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

  return (
    <AppShell
      title="Growth Tracking"
      subtitle="Monitor goal progress and measure observed changes after you act on advice"
    >
      {loading && <LoadingSkeleton rows={3} />}
      {!loading && error && <ErrorState message={error} onRetry={loadData} />}

      {!loading && !error && (
        <div className="space-y-6">
          {actionMsg && (
            <div className="rounded-input border border-border bg-bg-soft px-4 py-2 text-xs font-medium text-ink">
              {actionMsg}
            </div>
          )}

          {/* Goals Section */}
          <section className="rounded-card border border-border bg-surface p-6 shadow-card">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="font-heading text-lg font-bold text-ink">Creator Goals</h2>
                <p className="text-xs text-ink-2">
                  Set realistic milestones computed directly from your synced channel metrics.
                </p>
              </div>
              <form onSubmit={handleCreateGoal} className="flex flex-wrap items-center gap-2">
                <select
                  aria-label="Goal metric"
                  value={metric}
                  onChange={(e) => setMetric(e.target.value)}
                  className="min-h-[40px] rounded-input border border-border bg-surface px-3 text-sm text-ink"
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
                  className="min-h-[40px] w-32 rounded-input border border-border px-3 text-sm text-ink"
                  placeholder="Target"
                />
                <button
                  type="submit"
                  disabled={savingGoal}
                  className="inline-flex min-h-[40px] items-center gap-1.5 rounded-button bg-primary px-4 text-sm font-semibold text-white hover:bg-primary-hover disabled:opacity-60"
                >
                  <Plus className="h-4 w-4" /> Add Goal
                </button>
              </form>
            </div>

            {goals.length === 0 ? (
              <div className="mt-4">
                <EmptyState
                  title="No goals yet"
                  description="Add a view, subscriber, or engagement goal above to track progress automatically."
                />
              </div>
            ) : (
              <div className="mt-4 grid gap-4 md:grid-cols-2">
                {goals.map((g) => (
                  <div
                    key={g.id}
                    className="rounded-input border border-border bg-bg-soft p-4 space-y-2"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-ink">
                        {METRIC_LABELS[g.metric] || g.metric}
                      </span>
                      <button
                        type="button"
                        aria-label={`Delete goal ${g.metric}`}
                        onClick={() => handleDeleteGoal(g.id)}
                        className="rounded-input p-1 text-ink-2 hover:bg-surface hover:text-danger"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                    <div className="flex items-baseline justify-between text-xs text-ink-2">
                      <span>
                        Current: <strong className="text-ink">{g.current_value}</strong> /{" "}
                        {g.target}
                      </span>
                      <span className="font-semibold text-primary">{g.progress_pct}%</span>
                    </div>
                    <div className="h-2.5 w-full overflow-hidden rounded-full bg-surface border border-border">
                      <div
                        className="h-full rounded-full bg-primary transition-all"
                        style={{ width: `${Math.min(100, g.progress_pct || 0)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Recommendation Outcomes Section */}
          <section className="rounded-card border border-border bg-surface p-6 shadow-card">
            <div className="flex items-center justify-between gap-2">
              <div>
                <h2 className="font-heading text-lg font-bold text-ink">
                  Recommendation Outcomes & Observed Changes
                </h2>
                <p className="text-xs text-ink-2">
                  Before/after results compare uploads against your prior baseline and include
                  a causal caveat.
                </p>
              </div>
              <TrendingUp className="h-5 w-5 text-primary" />
            </div>

            {trackedRecs.length === 0 ? (
              <div className="mt-4">
                <EmptyState
                  title="No recommendations tracked yet"
                  description="Generate and accept advice on the Recommendations page to track its observed impact here."
                />
              </div>
            ) : (
              <div className="mt-4 space-y-3">
                {trackedRecs.map((rec) => {
                  const outcome = outcomes[rec.id];
                  return (
                    <div
                      key={rec.id}
                      className="rounded-input border border-border bg-bg-soft p-4 space-y-2"
                    >
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="space-y-1 max-w-2xl">
                          <div className="flex items-center gap-2">
                            <span className="rounded-badge bg-surface px-2 py-0.5 text-[11px] font-semibold uppercase text-primary border border-border">
                              {rec.kind}
                            </span>
                            <span className="rounded-badge bg-surface px-2 py-0.5 text-[11px] font-medium text-ink-2 border border-border">
                              Status: {rec.status}
                            </span>
                          </div>
                          <p className="text-sm font-medium text-ink">{rec.text}</p>
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                          {(rec.status === "new" || rec.status === "suggested") && (
                            <button
                              type="button"
                              onClick={() => handleStatusChange(rec.id, "accepted")}
                              className="min-h-[36px] rounded-button border border-border bg-surface px-3 text-xs font-semibold text-ink hover:border-primary"
                            >
                              Accept
                            </button>
                          )}
                          {(rec.status === "new" ||
                            rec.status === "suggested" ||
                            rec.status === "accepted") && (
                            <button
                              type="button"
                              onClick={() => handleStatusChange(rec.id, "done")}
                              className="min-h-[36px] rounded-button bg-primary px-3 text-xs font-semibold text-white hover:bg-primary-hover"
                            >
                              Mark Done & Measure
                            </button>
                          )}
                          {(rec.status === "done" || rec.status === "measuring") && (
                            <button
                              type="button"
                              onClick={() => handleMeasure(rec.id)}
                              className="inline-flex min-h-[36px] items-center gap-1 rounded-button border border-primary bg-surface px-3 text-xs font-semibold text-primary hover:bg-bg-soft"
                            >
                              <RefreshCw className="h-3.5 w-3.5" /> Check Outcome
                            </button>
                          )}
                        </div>
                      </div>

                      {outcome && (
                        <div className="rounded-input border border-border bg-surface p-3 text-xs space-y-1">
                          <p className="font-semibold text-ink">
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
                          {outcome.caveat && <p className="text-ink-2 italic">{outcome.caveat}</p>}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </section>
        </div>
      )}
    </AppShell>
  );
}

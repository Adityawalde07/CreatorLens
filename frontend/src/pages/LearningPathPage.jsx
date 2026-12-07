import { RefreshCw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import AppShell from "../components/AppShell";
import { EmptyState, ErrorState, LoadingSkeleton } from "../components/ui/StateViews";
import api, { getErrorMessage } from "../lib/api";

const STATUS_OPTIONS = ["pending", "in_progress", "done", "skipped"];

export default function LearningPathPage() {
  const [plan, setPlan] = useState(null);
  const [loading, setLoading] = useState(true);
  const [rebuilding, setRebuilding] = useState(false);
  const [error, setError] = useState("");

  const loadPlan = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await api.get("/learning/plan");
      setPlan(res.data);
    } catch (err) {
      setError(getErrorMessage(err, "Could not load your 30-day learning plan."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadPlan();
  }, [loadPlan]);

  const handleRegenerate = async () => {
    setRebuilding(true);
    setError("");
    try {
      const res = await api.post("/learning/plan/regenerate");
      setPlan(res.data);
    } catch (err) {
      setError(getErrorMessage(err, "Could not regenerate learning plan."));
    } finally {
      setRebuilding(false);
    }
  };

  const handleTaskStatus = async (taskId, status) => {
    try {
      const res = await api.patch(`/learning/tasks/${taskId}`, { status });
      setPlan((prev) =>
        prev
          ? {
              ...prev,
              tasks: (prev.tasks || []).map((t) => (t.id === taskId ? res.data : t)),
            }
          : prev
      );
    } catch (err) {
      setError(getErrorMessage(err, "Failed to update task status."));
    }
  };

  const tasksByWeek = [1, 2, 3, 4].map((wk) => ({
    week: wk,
    items: (plan?.tasks || []).filter((t) => t.week === wk),
  }));

  const completedCount = (plan?.tasks || []).filter((t) => t.status === "done").length;
  const totalCount = (plan?.tasks || []).length;

  return (
    <AppShell
      title="Learning Path"
      subtitle="A structured 30-day roadmap tailored to your active channel findings"
    >
      {loading && <LoadingSkeleton rows={3} />}
      {!loading && error && <ErrorState message={error} onRetry={loadPlan} />}

      {!loading && !error && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-4 rounded-card border border-border bg-surface p-5 shadow-card">
            <div>
              <h2 className="font-heading text-lg font-bold text-ink">
                {plan?.title || "30-Day Personalized Creator Plan"}
              </h2>
              <p className="text-xs text-ink-2">
                {completedCount} of {totalCount} weekly tasks completed
              </p>
            </div>
            <button
              type="button"
              onClick={handleRegenerate}
              disabled={rebuilding}
              className="inline-flex min-h-[40px] items-center gap-2 rounded-button border border-border bg-surface px-4 text-sm font-semibold text-ink hover:border-primary disabled:opacity-60"
            >
              <RefreshCw className="h-4 w-4" />{" "}
              {rebuilding ? "Regenerating..." : "Refresh from Latest Findings"}
            </button>
          </div>

          {totalCount === 0 ? (
            <EmptyState
              title="No learning tasks yet"
              description="Connect a channel and click Refresh from Latest Findings to generate your weekly plan."
            />
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {tasksByWeek.map(({ week, items }) => (
                <section
                  key={week}
                  className="rounded-card border border-border bg-surface p-5 shadow-card space-y-3"
                >
                  <h3 className="font-heading text-base font-bold text-ink">Week {week}</h3>
                  {items.length === 0 ? (
                    <p className="text-xs text-ink-2">No tasks scheduled for Week {week}.</p>
                  ) : (
                    <div className="space-y-2.5">
                      {items.map((t) => (
                        <div
                          key={t.id}
                          className="rounded-input border border-border bg-bg-soft p-3 space-y-2"
                        >
                          <p className="text-sm font-medium text-ink">{t.task}</p>
                          <div className="flex items-center justify-between gap-2 text-xs text-ink-2">
                            <span>
                              {t.linked_finding_id ? "Linked to diagnostic finding" : "Core habit"}
                            </span>
                            <select
                              aria-label={`Status for task ${t.id}`}
                              value={t.status}
                              onChange={(e) => handleTaskStatus(t.id, e.target.value)}
                              className="min-h-[32px] rounded-input border border-border bg-surface px-2 text-xs text-ink"
                            >
                              {STATUS_OPTIONS.map((opt) => (
                                <option key={opt} value={opt}>
                                  {opt.replace("_", " ")}
                                </option>
                              ))}
                            </select>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </section>
              ))}
            </div>
          )}
        </div>
      )}
    </AppShell>
  );
}

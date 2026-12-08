import { RefreshCw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import AppShell from "../components/AppShell";
import { Badge, Button, Card, EmptyState, ErrorState, LoadingSkeleton } from "../components/ui";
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
      topBarRight={
        <Button variant="outline" size="sm" disabled={rebuilding} onClick={handleRegenerate}>
          <RefreshCw className={`h-3.5 w-3.5 ${rebuilding ? "animate-spin" : ""}`} />
          {rebuilding ? "Regenerating…" : "Refresh from Latest Findings"}
        </Button>
      }
    >
      {loading && <LoadingSkeleton rows={3} />}
      {!loading && error && <ErrorState message={error} onRetry={loadPlan} />}

      {!loading && !error && (
        <div className="space-y-6">
          <Card
            title={plan?.title || "30-Day Personalized Creator Plan"}
            subtitle={`${completedCount} of ${totalCount} weekly tasks completed`}
            action={
              <Badge tone={completedCount === totalCount && totalCount > 0 ? "success" : "primary"}>
                {totalCount > 0 ? `${Math.round((completedCount / totalCount) * 100)}% done` : "0% done"}
              </Badge>
            }
          >
            <div className="h-2.5 w-full overflow-hidden rounded-full border border-border bg-bg-soft">
              <div
                className="h-full rounded-full bg-primary transition-all"
                style={{ width: totalCount > 0 ? `${(completedCount / totalCount) * 100}%` : "0%" }}
              />
            </div>
          </Card>

          {totalCount === 0 ? (
            <EmptyState
              title="No learning tasks yet"
              description="Connect a channel and click Refresh from Latest Findings to generate your weekly plan."
            />
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {tasksByWeek.map(({ week, items }) => (
                <Card key={week} title={`Week ${week}`}>
                  {items.length === 0 ? (
                    <p className="text-xs text-ink-2">No tasks scheduled for Week {week}.</p>
                  ) : (
                    <div className="space-y-2.5">
                      {items.map((t) => (
                        <div
                          key={t.id}
                          className="rounded-button border border-border bg-bg-soft/75 p-3.5 space-y-2"
                        >
                          <p className="text-sm font-semibold text-ink">{t.task}</p>
                          <div className="flex items-center justify-between gap-2 text-xs text-ink-2">
                            <Badge tone="neutral">
                              {t.linked_finding_id ? "Linked to finding" : "Core habit"}
                            </Badge>
                            <select
                              aria-label={`Status for task ${t.id}`}
                              value={t.status}
                              onChange={(e) => handleTaskStatus(t.id, e.target.value)}
                              className="min-h-[34px] rounded-input border border-border bg-surface px-2.5 text-xs font-medium text-ink"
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
                </Card>
              ))}
            </div>
          )}
        </div>
      )}
    </AppShell>
  );
}

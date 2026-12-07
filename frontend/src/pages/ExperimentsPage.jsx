import { Plus } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import AppShell from "../components/AppShell";
import { EmptyState, ErrorState, LoadingSkeleton } from "../components/ui/StateViews";
import api, { getErrorMessage } from "../lib/api";

export default function ExperimentsPage() {
  const [experiments, setExperiments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [hypothesis, setHypothesis] = useState("");
  const [change, setChange] = useState("");
  const [creating, setCreating] = useState(false);

  const loadExperiments = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await api.get("/experiments");
      setExperiments(res.data || []);
    } catch (err) {
      setError(getErrorMessage(err, "Could not load experiments."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadExperiments();
  }, [loadExperiments]);

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!hypothesis.trim() || !change.trim()) return;
    setCreating(true);
    setError("");
    try {
      const res = await api.post("/experiments", {
        hypothesis: hypothesis.trim(),
        change: change.trim(),
      });
      setExperiments((prev) => [res.data, ...prev]);
      setHypothesis("");
      setChange("");
    } catch (err) {
      setError(getErrorMessage(err, "Failed to create experiment."));
    } finally {
      setCreating(false);
    }
  };

  const handleClose = async (expId) => {
    try {
      const res = await api.post(`/experiments/${expId}/close`, {
        notes: "Closed from Experiment Lab",
      });
      setExperiments((prev) => prev.map((x) => (x.id === expId ? res.data : x)));
    } catch (err) {
      setError(getErrorMessage(err, "Failed to close experiment."));
    }
  };

  return (
    <AppShell
      title="Experiment Lab"
      subtitle="Test one focused creative change at a time against your untouched control videos"
    >
      {loading && <LoadingSkeleton rows={3} />}
      {!loading && error && <ErrorState message={error} onRetry={loadExperiments} />}

      {!loading && !error && (
        <div className="space-y-6">
          <form
            onSubmit={handleCreate}
            className="rounded-card border border-border bg-surface p-6 shadow-card space-y-4"
          >
            <div>
              <h2 className="font-heading text-lg font-bold text-ink">Start a New Experiment</h2>
              <p className="text-xs text-ink-2">
                For randomized A/B thumbnail tests, pair this log with YouTube Studio&apos;s Test
                &amp; Compare.
              </p>
            </div>
            <div className="grid gap-3 md:grid-cols-2">
              <input
                aria-label="Experiment hypothesis"
                value={hypothesis}
                onChange={(e) => setHypothesis(e.target.value)}
                placeholder="Hypothesis (e.g., Shorter 45-char titles lift click rate)"
                className="min-h-[42px] rounded-input border border-border px-3 text-sm text-ink"
                required
              />
              <input
                aria-label="Experiment change"
                value={change}
                onChange={(e) => setChange(e.target.value)}
                placeholder="Specific change applied to upcoming uploads"
                className="min-h-[42px] rounded-input border border-border px-3 text-sm text-ink"
                required
              />
            </div>
            <button
              type="submit"
              disabled={creating}
              className="inline-flex min-h-[42px] items-center gap-2 rounded-button bg-primary px-5 text-sm font-semibold text-white hover:bg-primary-hover disabled:opacity-60"
            >
              <Plus className="h-4 w-4" /> {creating ? "Starting..." : "Launch Experiment"}
            </button>
          </form>

          {experiments.length === 0 ? (
            <EmptyState
              title="No experiments recorded yet"
              description="Log your first creative test above to compare before/after views with an explicit control set."
            />
          ) : (
            <div className="space-y-4">
              {experiments.map((exp) => (
                <article
                  key={exp.id}
                  className="rounded-card border border-border bg-surface p-5 shadow-card space-y-3"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <span className="inline-block rounded-badge border border-border bg-bg-soft px-2.5 py-0.5 text-xs font-semibold uppercase text-primary">
                        {exp.status}
                      </span>
                      <h3 className="mt-1 font-heading text-base font-bold text-ink">
                        {exp.hypothesis}
                      </h3>
                      <p className="text-xs text-ink-2">Change: {exp.change}</p>
                    </div>
                    {exp.status === "active" && (
                      <button
                        type="button"
                        onClick={() => handleClose(exp.id)}
                        className="min-h-[38px] rounded-button border border-primary px-4 text-xs font-semibold text-primary hover:bg-bg-soft"
                      >
                        Close & Compare Results
                      </button>
                    )}
                  </div>

                  {exp.before && (
                    <p className="text-xs text-ink-2">
                      Control group ({exp.before.sample_size} prior videos):{" "}
                      <strong className="text-ink">{exp.before.median_views}</strong> median
                      views
                    </p>
                  )}

                  {exp.result && (
                    <div className="rounded-input border border-border bg-bg-soft p-3 text-xs space-y-1">
                      <p className="font-semibold text-ink">
                        {exp.result.label}:{" "}
                        {exp.result.observed_views_change_pct !== undefined
                          ? `${exp.result.observed_views_change_pct}% vs control`
                          : "Insufficient data"}
                      </p>
                      {exp.result.notes && <p className="text-ink-2">{exp.result.notes}</p>}
                    </div>
                  )}

                  {exp.caveat && <p className="text-xs italic text-ink-2">{exp.caveat}</p>}
                </article>
              ))}
            </div>
          )}
        </div>
      )}
    </AppShell>
  );
}

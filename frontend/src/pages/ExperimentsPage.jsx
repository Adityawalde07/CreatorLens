import { FlaskConical, Plus } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import AppShell from "../components/AppShell";
import { Badge, Button, Card, EmptyState, ErrorState, IconTile, Input, LoadingSkeleton } from "../components/ui";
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
          <Card
            title="Start a New Experiment"
            subtitle="For randomized A/B thumbnail tests, pair this log with YouTube Studio's Test & Compare."
            action={<IconTile icon={FlaskConical} tone="primary" size="sm" />}
          >
            <form onSubmit={handleCreate} className="space-y-4">
              <div className="grid gap-3 md:grid-cols-2">
                <Input
                  id="exp-hypothesis"
                  aria-label="Experiment hypothesis"
                  value={hypothesis}
                  onChange={(e) => setHypothesis(e.target.value)}
                  placeholder="Hypothesis (e.g., Shorter 45-char titles lift click rate)"
                  required
                />
                <Input
                  id="exp-change"
                  aria-label="Experiment change"
                  value={change}
                  onChange={(e) => setChange(e.target.value)}
                  placeholder="Specific change applied to upcoming uploads"
                  required
                />
              </div>
              <Button type="submit" disabled={creating}>
                <Plus className="h-4 w-4" /> {creating ? "Starting…" : "Launch Experiment"}
              </Button>
            </form>
          </Card>

          {experiments.length === 0 ? (
            <EmptyState
              title="No experiments recorded yet"
              description="Log your first creative test above to compare before/after views with an explicit control set."
            />
          ) : (
            <div className="space-y-4">
              {experiments.map((exp) => (
                <article key={exp.id} className="card-frosted rounded-card p-5 space-y-3">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <Badge tone={exp.status === "active" ? "primary" : "success"} className="uppercase">
                        {exp.status}
                      </Badge>
                      <h3 className="mt-1.5 font-heading text-base font-bold text-ink">
                        {exp.hypothesis}
                      </h3>
                      <p className="text-xs text-ink-2">Change: {exp.change}</p>
                    </div>
                    {exp.status === "active" && (
                      <Button variant="outline" size="sm" onClick={() => handleClose(exp.id)}>
                        Close &amp; Compare Results
                      </Button>
                    )}
                  </div>

                  {exp.before && (
                    <p className="text-xs text-ink-2">
                      Control group ({exp.before.sample_size} prior videos):{" "}
                      <strong className="text-ink">{exp.before.median_views}</strong> median views
                    </p>
                  )}

                  {exp.result && (
                    <div className="rounded-button border border-border bg-bg-soft p-3.5 text-xs space-y-1">
                      <p className="font-bold text-ink">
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

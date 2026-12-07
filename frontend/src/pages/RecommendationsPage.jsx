import { Check, Clock, Copy, Lightbulb, Sparkles, Tag } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import AppShell from "../components/AppShell";
import { DemoBadge, EmptyState, ErrorState, LoadingSkeleton } from "../components/ui/StateViews";
import api, { getErrorMessage } from "../lib/api";

const TABS = [
  { id: "all", label: "All" },
  { id: "titles", label: "Title & Tags" },
  { id: "thumbnail-tips", label: "Thumbnail" },
  { id: "descriptions", label: "Description" },
  { id: "posting-times", label: "Posting Time" },
  { id: "ideas", label: "Content Ideas" },
];

export default function RecommendationsPage() {
  const [tab, setTab] = useState("all");
  const [topic, setTopic] = useState("");
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [copiedId, setCopiedId] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadRecommendations = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await api.get("/recommendations");
      setItems(res.data || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadRecommendations();
  }, [loadRecommendations]);

  const handleGenerate = async (kind) => {
    setGenerating(true);
    setError("");
    setNotice("");
    try {
      const endpoint = `/recommendations/${kind}`;
      await api.post(endpoint, kind === "posting-times" ? {} : { topic });
      setNotice(`Generated grounded ${kind.replace("-", " ")} suggestions.`);
      await loadRecommendations();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setGenerating(false);
    }
  };

  const handleStatus = async (id, nextStatus) => {
    setError("");
    try {
      await api.patch(`/recommendations/${id}`, { status: nextStatus });
      setNotice(`Recommendation marked as ${nextStatus}.`);
      await loadRecommendations();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleCopy = async (id, text) => {
    try {
      await navigator.clipboard?.writeText(text);
    } catch {
      // Clipboard may be unavailable in test environments
    }
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1500);
  };

  const visibleItems = items.filter((it) => {
    if (tab === "all") return true;
    if (tab === "titles") return it.kind === "titles" || it.kind === "tags";
    return it.kind === tab;
  });

  return (
    <AppShell
      title="Personalized Recommendations"
      subtitle="Actionable suggestions grounded in your own channel history"
    >
      <div className="space-y-6">
        {/* Filter tabs matching mockup #7 */}
        <div className="flex flex-wrap gap-2" role="tablist" aria-label="Recommendation categories">
          {TABS.map((t) => (
            <button
              key={t.id}
              type="button"
              role="tab"
              aria-selected={tab === t.id}
              onClick={() => setTab(t.id)}
              className={`min-h-[44px] rounded-button px-4 py-2 text-sm font-semibold transition-colors ${
                tab === t.id
                  ? "bg-primary text-white"
                  : "border border-border bg-surface text-ink-2 hover:text-ink"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {/* Generator bar */}
        <div className="rounded-card border border-border bg-surface p-5 shadow-card">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-heading text-base font-bold text-ink">
              Generate Grounded Suggestions
            </h2>
            <DemoBadge />
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            <input
              type="text"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="Optional topic (defaults to your top-performing video)…"
              className="min-h-[44px] flex-1 min-w-[220px] rounded-input border border-border px-3.5 py-2 text-sm"
            />
            {[
              { kind: "titles", label: "Generate Titles" },
              { kind: "tags", label: "Tags" },
              { kind: "descriptions", label: "Description" },
              { kind: "ideas", label: "Ideas" },
              { kind: "thumbnail-tips", label: "Thumbnail Tips" },
              { kind: "posting-times", label: "Posting Time" },
            ].map((btn) => (
              <button
                key={btn.kind}
                type="button"
                disabled={generating}
                onClick={() => handleGenerate(btn.kind)}
                className="min-h-[44px] rounded-button border border-border bg-bg-soft px-3.5 py-2 text-xs font-semibold text-ink hover:border-primary disabled:opacity-50"
              >
                {btn.label}
              </button>
            ))}
          </div>
        </div>

        {notice && (
          <div role="status" className="rounded-input border border-success/40 bg-success/5 p-3 text-sm text-success">
            {notice}
          </div>
        )}
        {error && <ErrorState message={error} onRetry={loadRecommendations} />}

        {loading ? (
          <LoadingSkeleton rows={3} />
        ) : visibleItems.length === 0 ? (
          <EmptyState
            title="No recommendations yet in this category"
            description="Click any generator button above to create suggestions grounded in your channel's top videos."
            actionLabel="Generate Titles"
            onAction={() => handleGenerate("titles")}
          />
        ) : (
          <div className="space-y-3">
            {visibleItems.map((rec) => (
              <article
                key={rec.id}
                className="flex flex-wrap items-center justify-between gap-4 rounded-card border border-border bg-surface p-5 shadow-card"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="inline-flex items-center gap-1 rounded-input bg-bg-soft px-2 py-0.5 text-xs font-semibold capitalize text-primary">
                      {rec.kind === "posting-times" ? (
                        <Clock className="h-3 w-3" />
                      ) : rec.kind === "tags" ? (
                        <Tag className="h-3 w-3" />
                      ) : rec.kind === "ideas" ? (
                        <Lightbulb className="h-3 w-3" />
                      ) : (
                        <Sparkles className="h-3 w-3" />
                      )}
                      {rec.kind}
                    </span>
                    <span className="rounded-input border border-border px-2 py-0.5 text-xs capitalize text-ink-2">
                      {rec.status}
                    </span>
                  </div>
                  <p className="mt-2 whitespace-pre-wrap text-sm font-semibold text-ink">
                    {rec.text}
                  </p>
                  {rec.why && <p className="mt-1 text-xs text-ink-2">Why: {rec.why}</p>}
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleCopy(rec.id, rec.text)}
                    className="inline-flex min-h-[44px] items-center gap-1.5 rounded-button border border-border bg-bg-soft px-3.5 py-2 text-xs font-semibold text-ink hover:border-primary"
                  >
                    {copiedId === rec.id ? (
                      <Check className="h-3.5 w-3.5 text-success" />
                    ) : (
                      <Copy className="h-3.5 w-3.5" />
                    )}
                    {copiedId === rec.id ? "Copied" : "Copy"}
                  </button>
                  {rec.status === "new" && (
                    <button
                      type="button"
                      onClick={() => handleStatus(rec.id, "accepted")}
                      className="min-h-[44px] rounded-button bg-primary px-4 py-2 text-xs font-semibold text-white hover:bg-primary-hover"
                    >
                      Use / Save to plan
                    </button>
                  )}
                  {rec.status === "accepted" && (
                    <button
                      type="button"
                      onClick={() => handleStatus(rec.id, "done")}
                      className="min-h-[44px] rounded-button bg-success px-4 py-2 text-xs font-semibold text-white"
                    >
                      Mark Done
                    </button>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}

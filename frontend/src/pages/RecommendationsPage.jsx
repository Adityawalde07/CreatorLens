import { Check, Clock, Copy, Lightbulb, Sparkles, Tag, Youtube } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import AppShell from "../components/AppShell";
import {
  Badge,
  Button,
  Card,
  DemoBadge,
  EmptyState,
  ErrorState,
  IconTile,
  Input,
  LoadingSkeleton,
  Tabs,
  Toast,
} from "../components/ui";
import api, { getErrorMessage } from "../lib/api";

const TABS = [
  { value: "all", label: "All" },
  { value: "titles", label: "Title & Tags" },
  { value: "thumbnail-tips", label: "Thumbnail" },
  { value: "descriptions", label: "Description" },
  { value: "posting-times", label: "Posting Time" },
  { value: "ideas", label: "Content Ideas" },
];

const KIND_META = {
  titles: { icon: Youtube, tone: "danger" },
  tags: { icon: Tag, tone: "accent" },
  "posting-times": { icon: Clock, tone: "warning" },
  ideas: { icon: Lightbulb, tone: "success" },
  descriptions: { icon: Sparkles, tone: "primary" },
  "thumbnail-tips": { icon: Sparkles, tone: "primary" },
};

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
      subtitle="Actionable steps grounded in your own channel history"
    >
      <div className="space-y-6">
        <Tabs
          ariaLabel="Recommendation categories"
          value={tab}
          onChange={setTab}
          items={TABS}
        />

        <Card
          title="Generate Grounded Suggestions"
          subtitle="Defaults to your best performing video if topic is left blank"
          action={<DemoBadge />}
        >
          <div className="flex flex-wrap items-end gap-2.5">
            <div className="min-w-[240px] flex-1">
              <Input
                id="rec-topic"
                type="text"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="Optional topic (e.g., Camera Settings for Beginners)…"
              />
            </div>
            {[
              { kind: "titles", label: "Generate Titles" },
              { kind: "tags", label: "Tags" },
              { kind: "descriptions", label: "Description" },
              { kind: "ideas", label: "Ideas" },
              { kind: "thumbnail-tips", label: "Thumbnail Tips" },
              { kind: "posting-times", label: "Posting Time" },
            ].map((btn) => (
              <Button
                key={btn.kind}
                variant="outline"
                size="sm"
                disabled={generating}
                onClick={() => handleGenerate(btn.kind)}
                className="min-h-[44px]"
              >
                {btn.label}
              </Button>
            ))}
          </div>
        </Card>

        <Toast message={notice} onDismiss={() => setNotice("")} />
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
            {visibleItems.map((rec) => {
              const meta = KIND_META[rec.kind] || { icon: Sparkles, tone: "primary" };
              return (
                <article
                  key={rec.id}
                  className="card-frosted flex flex-wrap items-center justify-between gap-4 rounded-card p-5 transition hover:border-primary/35"
                >
                  <div className="flex min-w-0 flex-1 items-start gap-3.5">
                    <IconTile icon={meta.icon} tone={meta.tone} />
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge tone={meta.tone} className="capitalize">
                          {rec.kind.replace("-", " ")}
                        </Badge>
                        <Badge tone="neutral" className="capitalize">
                          {rec.status}
                        </Badge>
                      </div>
                      <p className="mt-1.5 whitespace-pre-wrap text-sm font-semibold text-ink">
                        {rec.text}
                      </p>
                      {rec.why && <p className="mt-1 text-xs text-ink-2">Why: {rec.why}</p>}
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <Button variant="outline" size="sm" onClick={() => handleCopy(rec.id, rec.text)}>
                      {copiedId === rec.id ? (
                        <Check className="h-3.5 w-3.5 text-success" />
                      ) : (
                        <Copy className="h-3.5 w-3.5" />
                      )}
                      {copiedId === rec.id ? "Copied" : "Copy"}
                    </Button>
                    {rec.status === "new" && (
                      <Button size="sm" onClick={() => handleStatus(rec.id, "accepted")}>
                        Use / Save to plan
                      </Button>
                    )}
                    {rec.status === "accepted" && (
                      <Button size="sm" onClick={() => handleStatus(rec.id, "done")}>
                        Mark Done
                      </Button>
                    )}
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </div>
    </AppShell>
  );
}

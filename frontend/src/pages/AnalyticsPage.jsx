import { AlertCircle, CheckCircle2, HelpCircle, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import AppShell from "../components/AppShell";
import {
  Badge,
  Button,
  Card,
  ConfidenceBadge,
  EmptyState,
  ErrorState,
  IconTile,
  LoadingSkeleton,
  ProgressRing,
  Tabs,
  Toast,
} from "../components/ui";
import api, { getErrorMessage } from "../lib/api";

const TABS = [
  { value: "Overview", label: "Overview" },
  { value: "YouTube", label: "YouTube" },
  { value: "Instagram", label: "Instagram" },
  { value: "Content", label: "Content Quality" },
  { value: "Audience", label: "Audience" },
];

function AuthHeatmapImage({ endpoint, params, alt, caption }) {
  const [src, setSrc] = useState(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    let objUrl = null;
    setFailed(false);
    api
      .get(endpoint, { params, responseType: "blob" })
      .then((res) => {
        if (!active) return;
        objUrl = URL.createObjectURL(res.data);
        setSrc(objUrl);
      })
      .catch(() => {
        if (active) setFailed(true);
      });
    return () => {
      active = false;
      if (objUrl) URL.revokeObjectURL(objUrl);
    };
  }, [endpoint, params]);

  return (
    <figure className="card-frosted rounded-card p-4">
      {failed ? (
        <p className="py-12 text-center text-xs text-ink-2">Could not load chart right now.</p>
      ) : src ? (
        <img src={src} alt={alt} className="w-full rounded-button border border-border/50" />
      ) : (
        <div className="h-48 animate-pulse rounded-button bg-bg-soft" />
      )}
      <figcaption className="mt-2.5 text-xs text-ink-2">{caption}</figcaption>
    </figure>
  );
}

export default function AnalyticsPage() {
  const navigate = useNavigate();
  const [tab, setTab] = useState("Overview");
  const [findingsData, setFindingsData] = useState(null);
  const [overview, setOverview] = useState(null);
  const [contentItems, setContentItems] = useState([]);
  const [showExplain, setShowExplain] = useState(false);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const platformParam = tab === "YouTube" ? "youtube" : tab === "Instagram" ? "instagram" : "";

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError("");
    const params = platformParam ? { platform: platformParam } : undefined;
    try {
      const [fRes, ovRes, cRes] = await Promise.all([
        api.get("/findings", { params }),
        api.get("/analytics/overview", { params }),
        api.get("/analytics/content", { params }),
      ]);
      setFindingsData(fRes.data);
      setOverview(ovRes.data);
      setContentItems(cRes.data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [platformParam]);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const handleRefreshFindings = async () => {
    setRefreshing(true);
    setNotice("");
    const params = platformParam ? { platform: platformParam } : undefined;
    try {
      const res = await api.post("/findings/refresh", null, { params });
      setFindingsData(res.data);
      setNotice("Findings refreshed from your latest channel snapshots.");
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setRefreshing(false);
    }
  };

  const handleAddToPlan = async (findingId) => {
    try {
      await api.patch(`/findings/${findingId}`, { status: "acknowledged" });
      setNotice("Finding added to your active focus list.");
      await loadAnalytics();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const score = findingsData?.health_score;
  const pct = Math.max(0, Math.min(100, score?.total_score || 0));
  const chartParams = platformParam ? { platform: platformParam } : undefined;

  return (
    <AppShell
      title="Detailed AI Analysis"
      subtitle="In-depth findings with evidence, confidence, transparent health breakdown, and heatmaps"
      isDemo={Boolean(findingsData?.is_demo)}
      topBarRight={
        <Button variant="outline" size="sm" disabled={refreshing} onClick={handleRefreshFindings}>
          <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`} />
          {refreshing ? "Refreshing…" : "Refresh Findings"}
        </Button>
      }
    >
      <div className="space-y-6">
        <Tabs
          ariaLabel="Analytics sections"
          variant="underline"
          value={tab}
          onChange={setTab}
          items={TABS}
        />

        <Toast message={notice} onDismiss={() => setNotice("")} />

        {loading ? (
          <LoadingSkeleton rows={4} />
        ) : error ? (
          <ErrorState message={error} onRetry={loadAnalytics} />
        ) : !overview?.channel ? (
          <EmptyState
            title={
              tab === "Instagram"
                ? "No Instagram Professional channel connected"
                : "No channel data yet for this view"
            }
            description="Connect your account in Connections or upload a CSV export to view findings and heatmaps."
            actionLabel="Go to Connections"
            onAction={() => navigate("/connections")}
          />
        ) : (
          <>
            {/* Health Score ring + Findings grid matching mockup #5 */}
            <div className="grid gap-6 lg:grid-cols-3">
              <Card title="Channel Health Score" subtitle="Four equal 25-point pillars">
                <div className="flex flex-col items-center text-center">
                  <ProgressRing score={pct} max={100} label="Score" size={146} />
                  <p className="mt-3 font-heading text-base font-bold text-ink">{score?.label}</p>

                  <button
                    type="button"
                    onClick={() => setShowExplain((v) => !v)}
                    className="mt-1.5 inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline"
                  >
                    <HelpCircle className="h-3.5 w-3.5" />
                    How is this calculated?
                  </button>
                  {showExplain && (
                    <p className="mt-2.5 rounded-button border border-border bg-bg-soft p-3 text-left text-xs text-ink-2">
                      {score?.how_is_this_calculated}
                    </p>
                  )}
                </div>

                <div className="mt-6 space-y-3.5">
                  {(score?.components || []).map((c) => (
                    <div key={c.name}>
                      <div className="flex justify-between text-xs font-semibold text-ink">
                        <span>{c.name}</span>
                        <span>
                          {c.score}/{c.max_score}
                        </span>
                      </div>
                      <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-bg-soft">
                        <div
                          className="h-full rounded-full bg-primary transition-all"
                          style={{ width: `${(c.score / c.max_score) * 100}%` }}
                        />
                      </div>
                      <p className="mt-1 text-[11px] text-ink-2">{c.summary}</p>
                    </div>
                  ))}
                </div>
              </Card>

              <section className="space-y-4 lg:col-span-2">
                <div className="flex items-center justify-between">
                  <h2 className="font-heading text-lg font-bold text-ink">
                    Key Insights &amp; Findings ({findingsData?.findings?.length || 0})
                  </h2>
                  <Badge tone="neutral">Updated from latest sync</Badge>
                </div>

                {(findingsData?.findings || []).map((f) => (
                  <article key={f.id} className="card-frosted rounded-card p-5 space-y-3.5">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="flex items-start gap-3">
                        <IconTile
                          icon={f.status === "resolved" ? CheckCircle2 : AlertCircle}
                          tone={f.status === "resolved" ? "success" : "danger"}
                          size="sm"
                        />
                        <div>
                          <h3 className="font-heading text-base font-bold text-ink">{f.problem}</h3>
                          <p className="mt-0.5 text-xs text-ink-2">
                            Monitor: <code>{f.monitor_metric}</code> · Status:{" "}
                            <span className="capitalize">{f.status}</span>
                          </p>
                        </div>
                      </div>
                      <ConfidenceBadge level={f.confidence} />
                    </div>

                    <div className="grid gap-3 rounded-button border border-border/70 bg-bg-soft/75 p-4 text-xs sm:grid-cols-2">
                      <div>
                        <p className="font-semibold text-ink">Evidence</p>
                        <ul className="mt-1 space-y-0.5 text-ink-2">
                          {Object.entries(f.evidence || {}).map(([k, v]) => (
                            <li key={k}>
                              <span className="font-medium text-ink">
                                {k.replaceAll("_", " ")}:
                              </span>{" "}
                              {String(v)}
                            </li>
                          ))}
                        </ul>
                      </div>
                      <div>
                        <p className="font-semibold text-ink">Possible explanation</p>
                        <p className="mt-1 text-ink-2">{f.possible_cause}</p>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <p className="text-sm text-ink">
                        <strong className="font-semibold">Suggested action:</strong> {f.action}
                      </p>
                      {f.status === "open" && (
                        <Button size="sm" onClick={() => handleAddToPlan(f.id)}>
                          Add to my plan
                        </Button>
                      )}
                    </div>
                  </article>
                ))}

                {(!findingsData?.findings || findingsData.findings.length === 0) && (
                  <EmptyState
                    title="No weakness findings detected"
                    description="Your recent uploads look steady across cadence, engagement, and retention."
                  />
                )}
              </section>
            </div>

            {(tab === "Content" || tab === "Overview") && overview.format_split?.length > 0 && (
              <Card
                title="Shorts / Reels vs Long-Form Performance"
                subtitle="Short-form and long-form videos are evaluated separately so duration differences do not skew averages."
              >
                <div className="grid gap-4 sm:grid-cols-2">
                  {overview.format_split.map((s) => (
                    <div
                      key={s.kind_group}
                      className="rounded-button border border-border bg-bg-soft/75 p-4"
                    >
                      <h3 className="font-heading text-sm font-bold text-ink">
                        {s.kind_group === "shorts" ? "Shorts / Reels" : "Long-Form Videos"}
                      </h3>
                      <p className="mt-1 text-xs text-ink-2">{s.count} items analyzed</p>
                      <p className="mt-2 text-sm font-semibold text-ink">
                        Median views: {s.median_views.toLocaleString()} · Avg engagement:{" "}
                        {(s.avg_engagement_rate * 100).toFixed(1)}%
                      </p>
                    </div>
                  ))}
                </div>
              </Card>
            )}

            {tab === "Content" && (
              <Card title={`All Content (${contentItems.length})`}>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-border text-xs font-semibold text-ink-2">
                        <th className="py-2.5 pr-4">Title</th>
                        <th className="py-2.5 pr-4">Format</th>
                        <th className="py-2.5 pr-4">Views</th>
                        <th className="py-2.5 pr-4">Engagement</th>
                        <th className="py-2.5">CTR</th>
                      </tr>
                    </thead>
                    <tbody>
                      {contentItems.slice(0, 20).map((it) => (
                        <tr key={it.id} className="border-b border-border/50 hover:bg-bg-soft/40">
                          <td className="py-3 pr-4 font-medium text-ink">{it.title}</td>
                          <td className="py-3 pr-4 capitalize text-ink-2">{it.kind}</td>
                          <td className="py-3 pr-4 font-semibold">{it.views.toLocaleString()}</td>
                          <td className="py-3 pr-4">{(it.engagement_rate * 100).toFixed(1)}%</td>
                          <td className="py-3">
                            {it.ctr !== null ? `${(it.ctr * 100).toFixed(1)}%` : "Unavailable"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>
            )}

            <section className="space-y-4">
              <h2 className="font-heading text-lg font-bold text-ink">Channel Heatmaps</h2>
              <div className="grid gap-6 lg:grid-cols-2">
                <AuthHeatmapImage
                  endpoint="/charts/posting-time"
                  params={chartParams}
                  alt="Posting time relative views heatmap with sparse cells greyed out"
                  caption="Posting time slots with fewer than 2 videos are greyed out rather than guessed."
                />
                <AuthHeatmapImage
                  endpoint="/charts/correlation"
                  params={chartParams}
                  alt="Spearman correlation heatmap between channel metrics"
                  caption="Spearman correlation shows relationships in your data, not proof of causation."
                />
                <AuthHeatmapImage
                  endpoint="/charts/upload-calendar"
                  params={chartParams}
                  alt="Upload consistency calendar over the last 26 weeks"
                  caption="26-week upload calendar showing posting cadence."
                />
                <AuthHeatmapImage
                  endpoint="/charts/retention"
                  params={chartParams}
                  alt="Audience retention heatmap across recent videos"
                  caption="Audience retention across 100 normalized time bins (newest video at top)."
                />
              </div>
            </section>
          </>
        )}
      </div>
    </AppShell>
  );
}

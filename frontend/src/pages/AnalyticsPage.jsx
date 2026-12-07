import { AlertCircle, CheckCircle2, HelpCircle, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import AppShell from "../components/AppShell";
import {
  ConfidenceBadge,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
} from "../components/ui/StateViews";
import api, { getErrorMessage } from "../lib/api";

const TABS = ["Overview", "YouTube", "Instagram", "Content", "Audience"];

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
    <figure className="rounded-card border border-border bg-surface p-4 shadow-card">
      {failed ? (
        <p className="text-xs text-ink-2">Could not load chart right now.</p>
      ) : src ? (
        <img src={src} alt={alt} className="w-full rounded-input" />
      ) : (
        <div className="h-48 animate-pulse rounded-input bg-bg-soft" />
      )}
      <figcaption className="mt-2 text-xs text-ink-2">{caption}</figcaption>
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
  const radius = 44;
  const circumference = 2 * Math.PI * radius;
  const pct = Math.max(0, Math.min(100, score?.total_score || 0));
  const dashOffset = circumference * (1 - pct / 100);

  const chartParams = platformParam ? { platform: platformParam } : undefined;

  return (
    <AppShell
      title="Detailed AI Analysis"
      subtitle="Evidence-backed findings, transparent health score, and channel heatmaps"
      isDemo={Boolean(findingsData?.is_demo)}
    >
      <div className="space-y-6">
        {/* Tabs + Refresh */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div role="tablist" aria-label="Analytics sections" className="flex flex-wrap gap-2">
            {TABS.map((t) => (
              <button
                key={t}
                type="button"
                role="tab"
                aria-selected={tab === t}
                onClick={() => setTab(t)}
                className={`min-h-[44px] rounded-button px-4 py-2 text-sm font-semibold transition-colors ${
                  tab === t
                    ? "bg-primary text-white"
                    : "border border-border bg-surface text-ink-2 hover:text-ink"
                }`}
              >
                {t}
              </button>
            ))}
          </div>

          <button
            type="button"
            disabled={refreshing}
            onClick={handleRefreshFindings}
            className="inline-flex min-h-[44px] items-center gap-2 rounded-button border border-border bg-surface px-4 py-2 text-sm font-semibold text-ink hover:border-primary"
          >
            <RefreshCw className={`h-4 w-4 ${refreshing ? "animate-spin" : ""}`} />
            {refreshing ? "Refreshing…" : "Refresh Findings"}
          </button>
        </div>

        {notice && (
          <div role="status" className="rounded-input border border-success/40 bg-success/5 p-3 text-sm text-success">
            {notice}
          </div>
        )}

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
            {/* Health Score + Findings */}
            <div className="grid gap-6 lg:grid-cols-3">
              <section className="rounded-card border border-border bg-surface p-6 shadow-card">
                <h2 className="font-heading text-lg font-bold text-ink">Channel Health Score</h2>
                <div className="mt-4 flex flex-col items-center text-center">
                  <svg width="120" height="120" viewBox="0 0 120 120" aria-label={`Health score ${pct} out of 100`}>
                    <circle cx="60" cy="60" r={radius} fill="none" stroke="#E6E1F5" strokeWidth="10" />
                    <circle
                      cx="60"
                      cy="60"
                      r={radius}
                      fill="none"
                      stroke="#6D4AFF"
                      strokeWidth="10"
                      strokeLinecap="round"
                      strokeDasharray={circumference}
                      strokeDashoffset={dashOffset}
                      transform="rotate(-90 60 60)"
                    />
                    <text x="60" y="58" textAnchor="middle" className="fill-ink font-heading text-2xl font-bold">
                      {pct}
                    </text>
                    <text x="60" y="76" textAnchor="middle" className="fill-ink-2 text-xs">
                      / 100
                    </text>
                  </svg>
                  <p className="mt-2 font-heading text-base font-bold text-ink">{score?.label}</p>

                  <button
                    type="button"
                    onClick={() => setShowExplain((v) => !v)}
                    className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline"
                  >
                    <HelpCircle className="h-3.5 w-3.5" />
                    How is this calculated?
                  </button>
                  {showExplain && (
                    <p className="mt-2 rounded-input bg-bg-soft p-3 text-left text-xs text-ink-2">
                      {score?.how_is_this_calculated}
                    </p>
                  )}
                </div>

                <div className="mt-5 space-y-3">
                  {(score?.components || []).map((c) => (
                    <div key={c.name}>
                      <div className="flex justify-between text-xs font-medium text-ink">
                        <span>{c.name}</span>
                        <span>
                          {c.score}/{c.max_score}
                        </span>
                      </div>
                      <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-bg-soft">
                        <div
                          className="h-full rounded-full bg-primary"
                          style={{ width: `${(c.score / c.max_score) * 100}%` }}
                        />
                      </div>
                      <p className="mt-0.5 text-[11px] text-ink-2">{c.summary}</p>
                    </div>
                  ))}
                </div>
              </section>

              {/* Signature Finding Cards */}
              <section className="space-y-4 lg:col-span-2">
                <h2 className="font-heading text-lg font-bold text-ink">
                  Diagnostic Findings ({findingsData?.findings?.length || 0})
                </h2>
                {(findingsData?.findings || []).map((f) => (
                  <article
                    key={f.id}
                    className="rounded-card border border-border bg-surface p-5 shadow-card"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="flex items-start gap-2.5">
                        {f.status === "resolved" ? (
                          <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-success" />
                        ) : (
                          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-warning" />
                        )}
                        <div>
                          <h3 className="font-heading text-base font-bold text-ink">{f.problem}</h3>
                          <p className="text-xs text-ink-2">
                            Monitor: <code>{f.monitor_metric}</code> · Status:{" "}
                            <span className="capitalize">{f.status}</span>
                          </p>
                        </div>
                      </div>
                      <ConfidenceBadge level={f.confidence} />
                    </div>

                    <div className="mt-3 grid gap-3 rounded-input bg-bg-soft p-3.5 text-xs sm:grid-cols-2">
                      <div>
                        <p className="font-semibold text-ink">Evidence</p>
                        <ul className="mt-1 space-y-0.5 text-ink-2">
                          {Object.entries(f.evidence || {}).map(([k, v]) => (
                            <li key={k}>
                              <span className="font-medium text-ink">{k.replaceAll("_", " ")}:</span>{" "}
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

                    <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
                      <p className="text-sm text-ink">
                        <strong className="font-semibold">Next step:</strong> {f.action}
                      </p>
                      {f.status === "open" && (
                        <button
                          type="button"
                          onClick={() => handleAddToPlan(f.id)}
                          className="min-h-[40px] rounded-button bg-primary px-4 py-1.5 text-xs font-semibold text-white hover:bg-primary-hover"
                        >
                          Add to my plan
                        </button>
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

            {/* Shorts vs Long-form Split (Content tab or Overview) */}
            {(tab === "Content" || tab === "Overview") && overview.format_split?.length > 0 && (
              <section className="rounded-card border border-border bg-surface p-5 shadow-card">
                <h2 className="font-heading text-lg font-bold text-ink">
                  Shorts / Reels vs Long-Form Performance
                </h2>
                <p className="mt-1 text-xs text-ink-2">
                  Short-form and long-form videos are evaluated separately so duration differences do not skew averages.
                </p>
                <div className="mt-4 grid gap-4 sm:grid-cols-2">
                  {overview.format_split.map((s) => (
                    <div key={s.kind_group} className="rounded-input border border-border bg-bg-soft p-4">
                      <h3 className="font-heading text-sm font-bold text-ink">
                        {s.kind_group === "shorts" ? "Shorts / Reels" : "Long-Form Videos"}
                      </h3>
                      <p className="mt-1 text-xs text-ink-2">{s.count} items</p>
                      <p className="mt-2 text-sm font-semibold text-ink">
                        Median views: {s.median_views.toLocaleString()} · Avg engagement:{" "}
                        {(s.avg_engagement_rate * 100).toFixed(1)}%
                      </p>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {/* Content table when Content tab is active */}
            {tab === "Content" && (
              <section className="rounded-card border border-border bg-surface p-5 shadow-card">
                <h2 className="font-heading text-lg font-bold text-ink">
                  All Content ({contentItems.length})
                </h2>
                <div className="mt-4 overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-border text-xs text-ink-2">
                        <th className="py-2 pr-4">Title</th>
                        <th className="py-2 pr-4">Format</th>
                        <th className="py-2 pr-4">Views</th>
                        <th className="py-2 pr-4">Engagement</th>
                        <th className="py-2">CTR</th>
                      </tr>
                    </thead>
                    <tbody>
                      {contentItems.slice(0, 20).map((it) => (
                        <tr key={it.id} className="border-b border-border/60">
                          <td className="py-2.5 pr-4 font-medium text-ink">{it.title}</td>
                          <td className="py-2.5 pr-4 capitalize text-ink-2">{it.kind}</td>
                          <td className="py-2.5 pr-4">{it.views.toLocaleString()}</td>
                          <td className="py-2.5 pr-4">{(it.engagement_rate * 100).toFixed(1)}%</td>
                          <td className="py-2.5">
                            {it.ctr !== null ? `${(it.ctr * 100).toFixed(1)}%` : "Unavailable"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            )}

            {/* Heatmaps */}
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

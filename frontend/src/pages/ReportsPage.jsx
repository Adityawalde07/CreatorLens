import { Download, Image as ImageIcon, Plus, Trash2, Users } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import AppShell from "../components/AppShell";
import { EmptyState, ErrorState, LoadingSkeleton } from "../components/ui/StateViews";
import api, { getErrorMessage } from "../lib/api";

export default function ReportsPage() {
  const [calendarItems, setCalendarItems] = useState([]);
  const [reports, setReports] = useState([]);
  const [benchmark, setBenchmark] = useState(null);
  const [benchmarkDisabled, setBenchmarkDisabled] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [generating, setGenerating] = useState(false);

  // Calendar create form
  const [calTitle, setCalTitle] = useState("");
  const [calPlatform, setCalPlatform] = useState("youtube");
  const [calDate, setCalDate] = useState("2026-12-20T14:00");

  // Thumbnail analyser
  const [thumbResult, setThumbResult] = useState(null);
  const [thumbBusy, setThumbBusy] = useState(false);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [calRes, repRes, ovRes] = await Promise.all([
        api.get("/calendar/items"),
        api.get("/reports"),
        api.get("/analytics/overview", { params: { days: 28 } }).catch(() => null),
      ]);
      setCalendarItems(calRes.data || []);
      setReports(repRes.data || []);

      const channelId = ovRes?.data?.channel?.id;
      if (channelId) {
        try {
          const bmRes = await api.get(`/benchmarks/${channelId}`);
          setBenchmark(bmRes.data);
          setBenchmarkDisabled(false);
        } catch {
          setBenchmarkDisabled(true);
        }
      }
    } catch (err) {
      setError(getErrorMessage(err, "Could not load calendar and reports."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleAddCalendarItem = async (e) => {
    e.preventDefault();
    if (!calTitle.trim()) return;
    try {
      const isoDate = calDate.endsWith("Z") ? calDate : `${calDate}:00Z`;
      const res = await api.post("/calendar/items", {
        title: calTitle.trim(),
        platform: calPlatform,
        scheduled_at: isoDate,
      });
      setCalendarItems((prev) => [...prev, res.data]);
      setCalTitle("");
    } catch (err) {
      setError(getErrorMessage(err, "Failed to schedule calendar item."));
    }
  };

  const handleDeleteCalendarItem = async (itemId) => {
    try {
      await api.delete(`/calendar/items/${itemId}`);
      setCalendarItems((prev) => prev.filter((i) => i.id !== itemId));
    } catch (err) {
      setError(getErrorMessage(err, "Failed to remove calendar item."));
    }
  };

  const handleGenerateReport = async (period) => {
    setGenerating(true);
    setError("");
    try {
      const res = await api.post("/reports/generate", { period });
      setReports((prev) => [res.data, ...prev]);
    } catch (err) {
      setError(getErrorMessage(err, "Could not generate PDF report."));
    } finally {
      setGenerating(false);
    }
  };

  const handleDownloadReport = async (rep) => {
    try {
      const parsed = new URL(rep.download_url, window.location.origin);
      const exp = parsed.searchParams.get("exp");
      const sig = parsed.searchParams.get("sig");
      const res = await api.get(`/reports/${rep.id}/download`, {
        params: { exp, sig },
        responseType: "blob",
      });
      const url = URL.createObjectURL(res.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = `creatorlens-${rep.period}-${rep.id.slice(0, 8)}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(getErrorMessage(err, "Could not download report PDF."));
    }
  };

  const handleThumbnailUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setThumbBusy(true);
    setError("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await api.post("/thumbnails/analyse", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setThumbResult(res.data);
    } catch (err) {
      setError(getErrorMessage(err, "Thumbnail analysis failed."));
    } finally {
      setThumbBusy(false);
    }
  };

  return (
    <AppShell
      title="Calendar & Reports"
      subtitle="Plan uploads, export PDF reports, and measure thumbnail readability"
    >
      {loading && <LoadingSkeleton rows={3} />}
      {!loading && error && <ErrorState message={error} onRetry={loadAll} />}

      {!loading && !error && (
        <div className="space-y-6">
          {/* PDF Reports */}
          <section className="rounded-card border border-border bg-surface p-6 shadow-card space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="font-heading text-lg font-bold text-ink">PDF Performance Reports</h2>
                <p className="text-xs text-ink-2">
                  Downloadable weekly or monthly snapshots with charts and action summaries.
                </p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={generating}
                  onClick={() => handleGenerateReport("weekly")}
                  className="min-h-[40px] rounded-button bg-primary px-4 text-xs font-semibold text-white hover:bg-primary-hover disabled:opacity-60"
                >
                  Generate Weekly PDF
                </button>
                <button
                  type="button"
                  disabled={generating}
                  onClick={() => handleGenerateReport("monthly")}
                  className="min-h-[40px] rounded-button border border-border bg-surface px-4 text-xs font-semibold text-ink hover:border-primary disabled:opacity-60"
                >
                  Generate Monthly PDF
                </button>
              </div>
            </div>

            {reports.length === 0 ? (
              <EmptyState
                title="No reports generated yet"
                description="Generate your first weekly or monthly PDF report above."
              />
            ) : (
              <div className="space-y-2">
                {reports.map((rep) => (
                  <div
                    key={rep.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-input border border-border bg-bg-soft p-3.5"
                  >
                    <div>
                      <p className="text-sm font-semibold capitalize text-ink">
                        {rep.period} Growth Report
                      </p>
                      <p className="text-xs text-ink-2">
                        Generated {new Date(rep.created_at).toLocaleDateString()}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleDownloadReport(rep)}
                      className="inline-flex min-h-[36px] items-center gap-1.5 rounded-button border border-primary bg-surface px-3 text-xs font-semibold text-primary hover:bg-bg-soft"
                    >
                      <Download className="h-3.5 w-3.5" /> Download PDF
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Content Calendar */}
          <section className="rounded-card border border-border bg-surface p-6 shadow-card space-y-4">
            <h2 className="font-heading text-lg font-bold text-ink">Content Calendar</h2>
            <form onSubmit={handleAddCalendarItem} className="flex flex-wrap items-center gap-2">
              <input
                aria-label="Planned upload title"
                value={calTitle}
                onChange={(e) => setCalTitle(e.target.value)}
                placeholder="Planned video or reel title"
                className="min-h-[40px] flex-1 min-w-[200px] rounded-input border border-border px-3 text-sm text-ink"
                required
              />
              <select
                aria-label="Calendar platform"
                value={calPlatform}
                onChange={(e) => setCalPlatform(e.target.value)}
                className="min-h-[40px] rounded-input border border-border bg-surface px-3 text-sm text-ink"
              >
                <option value="youtube">YouTube</option>
                <option value="instagram">Instagram</option>
              </select>
              <input
                aria-label="Scheduled date"
                type="datetime-local"
                value={calDate}
                onChange={(e) => setCalDate(e.target.value)}
                className="min-h-[40px] rounded-input border border-border px-3 text-sm text-ink"
              />
              <button
                type="submit"
                className="inline-flex min-h-[40px] items-center gap-1.5 rounded-button bg-primary px-4 text-sm font-semibold text-white hover:bg-primary-hover"
              >
                <Plus className="h-4 w-4" /> Schedule
              </button>
            </form>

            {calendarItems.length === 0 ? (
              <EmptyState
                title="Calendar is empty"
                description="Add upcoming video ideas above to maintain your target upload cadence."
              />
            ) : (
              <div className="space-y-2">
                {calendarItems.map((item) => (
                  <div
                    key={item.id}
                    className="flex items-center justify-between gap-3 rounded-input border border-border bg-bg-soft p-3"
                  >
                    <div>
                      <p className="text-sm font-medium text-ink">{item.title}</p>
                      <p className="text-xs text-ink-2">
                        {item.platform} · {new Date(item.scheduled_at).toLocaleString()} ·{" "}
                        {item.status}
                      </p>
                    </div>
                    <button
                      type="button"
                      aria-label={`Delete ${item.title}`}
                      onClick={() => handleDeleteCalendarItem(item.id)}
                      className="rounded-input p-1.5 text-ink-2 hover:bg-surface hover:text-danger"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Thumbnail Readability Analyser */}
          <section className="rounded-card border border-border bg-surface p-6 shadow-card space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="font-heading text-lg font-bold text-ink">
                  Thumbnail Readability Analyser
                </h2>
                <p className="text-xs text-ink-2">
                  Measures resolution, brightness, contrast, and visual clutter. Never claims to
                  predict views.
                </p>
              </div>
              <label className="inline-flex min-h-[40px] cursor-pointer items-center gap-2 rounded-button border border-primary bg-surface px-4 text-xs font-semibold text-primary hover:bg-bg-soft">
                <ImageIcon className="h-4 w-4" />
                {thumbBusy ? "Analysing..." : "Upload Thumbnail (PNG/JPG)"}
                <input
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  onChange={handleThumbnailUpload}
                  className="hidden"
                />
              </label>
            </div>

            {thumbResult && (
              <div className="rounded-input border border-border bg-bg-soft p-4 space-y-2 text-xs">
                <div className="grid gap-3 sm:grid-cols-4">
                  <div>
                    <span className="text-ink-2">Resolution:</span>{" "}
                    <strong className="text-ink">
                      {thumbResult.width}×{thumbResult.height}
                    </strong>
                  </div>
                  <div>
                    <span className="text-ink-2">Contrast:</span>{" "}
                    <strong className="text-ink">{thumbResult.contrast}</strong>
                  </div>
                  <div>
                    <span className="text-ink-2">Clutter:</span>{" "}
                    <strong className="text-ink">{thumbResult.clutter_score}</strong>
                  </div>
                  <div>
                    <span className="text-ink-2">Readability:</span>{" "}
                    <strong className="text-ink">{thumbResult.text_readability}</strong>
                  </div>
                </div>
                <ul className="list-disc pl-4 text-ink">
                  {(thumbResult.suggestions || []).map((s, idx) => (
                    <li key={idx}>{s}</li>
                  ))}
                </ul>
                <p className="italic text-ink-2">{thumbResult.note}</p>
              </div>
            )}
          </section>

          {/* Optional Peer Benchmarking */}
          <section className="rounded-card border border-border bg-surface p-6 shadow-card space-y-2">
            <div className="flex items-center gap-2">
              <Users className="h-4 w-4 text-primary" />
              <h2 className="font-heading text-base font-bold text-ink">
                Public Peer Benchmarking
              </h2>
            </div>
            {benchmarkDisabled && (
              <p className="text-xs text-ink-2">
                Peer benchmarking is disabled in this environment (<code>FEATURE_BENCHMARKING</code>
                ). Enable it to compare against aggregated public channel medians.
              </p>
            )}
            {benchmark && (
              <div className="text-xs space-y-1 text-ink-2">
                <p className="font-semibold text-ink">
                  Peer group: {benchmark.niche} ({benchmark.size_band})
                </p>
                <p>
                  Your 28d views: <strong className="text-ink">{benchmark.your_28d?.views}</strong>{" "}
                  | Peer median per video:{" "}
                  <strong className="text-ink">
                    {benchmark.peer_medians?.median_views_per_video}
                  </strong>
                </p>
                <p className="italic">{benchmark.limits}</p>
              </div>
            )}
          </section>
        </div>
      )}
    </AppShell>
  );
}

import { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge, ErrorState, LoadingSkeleton, Modal, UnavailableMetricNotice } from "../ui";
import api, { getErrorMessage } from "../../lib/api";

export default function VideoDrilldownModal({ contentId, initialTitle, onClose }) {
  const [detail, setDetail] = useState(null);
  const [retention, setRetention] = useState(null);
  const [prediction, setPrediction] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!contentId) return;
    let active = true;
    setLoading(true);
    setError("");
    Promise.all([
      api.get(`/analytics/content/${contentId}`),
      api.get(`/analytics/retention/${contentId}`).catch(() => ({ data: null })),
      api.get(`/predictions/content/${contentId}`).catch(() => ({ data: null })),
    ])
      .then(([dRes, rRes, pRes]) => {
        if (!active) return;
        setDetail(dRes.data);
        setRetention(rRes.data);
        setPrediction(pRes.data);
      })
      .catch((err) => {
        if (active) setError(getErrorMessage(err, "Could not load video details."));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [contentId]);

  const retentionSeries = (retention?.bins || []).map((val, idx, arr) => ({
    pct: `${Math.round((idx / Math.max(1, arr.length - 1)) * 100)}%`,
    retention: Math.round(val * 1000) / 10,
  }));

  return (
    <Modal open={Boolean(contentId)} onClose={onClose} title={detail?.title || initialTitle || "Video Analytics"}>
      {loading ? (
        <LoadingSkeleton rows={3} />
      ) : error ? (
        <ErrorState message={error} />
      ) : detail ? (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone="primary" className="capitalize">
              {detail.platform} · {detail.kind}
            </Badge>
            {detail.provenance === "demo" && <Badge tone="neutral">Demo data</Badge>}
            <span className="text-xs text-ink-2">
              Published {new Date(detail.published_at).toLocaleDateString()}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-2.5 text-xs">
            <div className="rounded-button border border-border bg-bg-soft p-3">
              <p className="text-ink-2">Views</p>
              <p className="mt-0.5 font-heading text-lg font-bold text-ink">
                {detail.views.toLocaleString()}
              </p>
            </div>
            <div className="rounded-button border border-border bg-bg-soft p-3">
              <p className="text-ink-2">Engagement</p>
              <p className="mt-0.5 font-heading text-lg font-bold text-ink">
                {(detail.engagement_rate * 100).toFixed(1)}% ({detail.likes} likes, {detail.comments} comments)
              </p>
            </div>
            <div className="rounded-button border border-border bg-bg-soft p-3">
              <p className="text-ink-2">Click-Through Rate</p>
              <p className="mt-0.5 font-heading text-base font-bold text-ink">
                {detail.ctr !== null ? `${(detail.ctr * 100).toFixed(1)}%` : "Unavailable"}
              </p>
            </div>
            <div className="rounded-button border border-border bg-bg-soft p-3">
              <p className="text-ink-2">Avg Watch Time</p>
              <p className="mt-0.5 font-heading text-base font-bold text-ink">
                {detail.avg_view_duration !== null ? `${Math.round(detail.avg_view_duration)}s` : "Unavailable"}
              </p>
            </div>
          </div>

          {/* Audience retention curve */}
          <div className="rounded-button border border-border bg-surface p-3.5 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h4 className="font-heading text-sm font-bold text-ink">Audience Retention Curve</h4>
              {retention?.available && retention.drop_off_pct !== null && (
                <Badge tone="warning">Steepest drop ~{retention.drop_off_pct}% mark</Badge>
              )}
            </div>
            {retention?.available && retentionSeries.length > 0 ? (
              <div className="h-36 w-full">
                <ResponsiveContainer width="100%" height={140} minWidth={180}>
                  <AreaChart data={retentionSeries}>
                    <CartesianGrid strokeDasharray="4 4" stroke="#E6E1F5" vertical={false} />
                    <XAxis dataKey="pct" minTickGap={24} tick={{ fontSize: 10, fill: "#5B5775" }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 10, fill: "#5B5775" }} unit="%" />
                    <Tooltip formatter={(v) => [`${v}%`, "Retained"]} />
                    <Area
                      type="monotone"
                      dataKey="retention"
                      stroke="#6D4AFF"
                      fill="#EAE4FF"
                      strokeWidth={2}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <UnavailableMetricNotice
                reason={retention?.reason || "Retention curve is not available for this item."}
              />
            )}
          </div>

          {/* Expected range vs actual */}
          {prediction && (
            <div className="rounded-button border border-border bg-bg-soft/75 p-3.5 text-xs space-y-1">
              <p className="font-semibold text-ink">Expected Range vs Actual</p>
              {prediction.low !== null && prediction.high !== null ? (
                <p className="text-ink-2">
                  Expected range:{" "}
                  <strong className="text-ink">
                    {Math.round(prediction.low).toLocaleString()} –{" "}
                    {Math.round(prediction.high).toLocaleString()} views
                  </strong>{" "}
                  · Actual:{" "}
                  <strong className="text-ink">
                    {(prediction.actual ?? detail.views).toLocaleString()}
                  </strong>
                </p>
              ) : (
                <p className="text-ink-2">{prediction.reason}</p>
              )}
            </div>
          )}
        </div>
      ) : null}
    </Modal>
  );
}

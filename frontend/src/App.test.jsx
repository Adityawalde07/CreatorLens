import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "./App";
import { PRODUCT_NAME } from "./lib/constants";

vi.mock("./lib/api", () => ({
  setMemoryAccessToken: vi.fn(),
  getErrorMessage: (e, fb) => e?.message || fb,
  default: {
    get: vi.fn((url) => {
      if (url === "/health") {
        return Promise.resolve({
          data: { status: "ok", product: "CreatorLens AI", env: "test" },
        });
      }
      if (url === "/demo/overview") {
        return Promise.resolve({
          data: {
            is_demo: true,
            label: "Demo data",
            disclaimer: "Synthetic demo data",
            channel: { title: "Asha Tech & Studio (Demo data)", followers: 692 },
            overview: { views: 6420 },
            sample_findings: [{ code: "low_early_retention" }],
          },
        });
      }
      if (url === "/me") {
        return Promise.resolve({
          data: {
            user: {
              id: "u1",
              email: "asha@example.com",
              email_verified_at: "2026-12-01T00:00:00Z",
              totp_enabled: false,
            },
            profile: { display_name: "Asha", language: "en" },
          },
        });
      }
      if (url === "/integrations") {
        return Promise.resolve({
          data: { mode: "mock", feature_instagram: false, accounts: [] },
        });
      }
      if (url === "/integrations/availability") {
        return Promise.resolve({
          data: {
            platforms: {
              youtube: {
                views: { available: true, reason: "Provided by YouTube API." },
              },
            },
          },
        });
      }
      if (url?.startsWith("/analytics/overview")) {
        return Promise.resolve({
          data: {
            channel: {
              id: "ch1",
              platform: "youtube",
              handle: "@asha",
              title: "Asha Tech (Demo data)",
              followers: 692,
              total_views: 44280,
              last_synced_at: "2026-12-01T00:00:00Z",
            },
            is_demo: true,
            provenance: "demo",
            period_days: 28,
            current: {
              views: 6420,
              likes: 348,
              comments: 54,
              shares: 20,
              saves: 0,
              engagement_rate: 0.062,
              avg_ctr: 0.042,
              avg_view_duration_s: 190,
              uploads_count: 6,
            },
            previous: { views: 7800, likes: 400, comments: 60, engagement_rate: 0.059 },
            views_change_pct: -17.7,
            trend: "declining",
            platform_note: "Platforms kept separate.",
            format_split: [],
            top_content: [{ id: "v1", title: "Lighting Test", kind: "video", views: 1400, ctr: 0.052 }],
            worst_content: [],
          },
        });
      }
      if (url?.startsWith("/analytics/timeseries")) {
        return Promise.resolve({
          data: { points: [{ date: "2026-11-28", views: 400, followers: 690, likes: 22 }] },
        });
      }
      if (url === "/analytics/content/v1") {
        return Promise.resolve({
          data: {
            id: "v1",
            channel_id: "ch1",
            platform: "youtube",
            kind: "video",
            title: "Lighting Test",
            published_at: "2026-11-28T10:00:00Z",
            duration_s: 420,
            views: 1400,
            likes: 90,
            comments: 14,
            shares: 4,
            saves: 0,
            ctr: 0.052,
            avg_view_duration: 210,
            engagement_rate: 0.074,
            provenance: "demo",
          },
        });
      }
      if (url === "/analytics/retention/v1") {
        return Promise.resolve({
          data: {
            content_id: "v1",
            title: "Lighting Test",
            available: true,
            reason: "Loaded from latest retention snapshot.",
            bins: [1.0, 0.8, 0.65, 0.52, 0.44],
            drop_off_pct: 25,
            early_hook_retention: 0.8,
          },
        });
      }
      if (url === "/predictions/content/v1") {
        return Promise.resolve({
          data: {
            content_id: "v1",
            status: "ok",
            reason: "Pre-publish rolling baseline band.",
            low: 720,
            mid: 1200,
            high: 1920,
            actual: 1400,
          },
        });
      }
      if (url?.startsWith("/analytics/content")) {
        return Promise.resolve({ data: [] });
      }
      if (url === "/ml/forecast/subscribers") {
        return Promise.resolve({
          data: { status: "ok", horizon_days: 28, current_followers: 692, low: 705, mid: 730, high: 755 },
        });
      }
      if (url === "/genai/weekly-brief") {
        return Promise.resolve({
          data: {
            available: true,
            is_demo: true,
            language: "en",
            summary: "Weekly Brief: 6420 views recorded.",
            caveat: "Observed metrics only.",
          },
        });
      }
      if (url?.startsWith("/findings")) {
        return Promise.resolve({
          data: {
            is_demo: true,
            health_score: {
              total_score: 72,
              label: "Good Performance",
              how_is_this_calculated: "Equal 25-point pillars.",
              components: [
                { name: "Upload Consistency", score: 16, max_score: 25, summary: "Max gap 19d" },
              ],
            },
            findings: [
              {
                id: "f1",
                problem: "Upload gaps stretched recently.",
                confidence: "high",
                evidence: { max_gap_days: 19 },
                possible_cause: "Long gap",
                action: "Aim for weekly schedule.",
                monitor_metric: "upload_gap_days",
                status: "open",
              },
            ],
          },
        });
      }
      if (url?.startsWith("/charts/")) {
        return Promise.resolve({ data: new Blob(["png"], { type: "image/png" }) });
      }
      if (url === "/conversations") {
        return Promise.resolve({ data: [{ id: "c1", title: "Creator Assistant", language: "en" }] });
      }
      if (url === "/conversations/c1") {
        return Promise.resolve({
          data: {
            conversation: { id: "c1", title: "Creator Assistant", language: "en" },
            messages: [],
            suggested_questions: ["Why did my views change?"],
          },
        });
      }
      if (url === "/genai/usage") {
        return Promise.resolve({ data: { total_tokens: 120, monthly_quota: 50000 } });
      }
      if (url === "/recommendations") {
        return Promise.resolve({
          data: [
            {
              id: "r1",
              kind: "titles",
              text: "3 Mistakes Beginners Make With Camera Settings",
              why: "Based on your top video.",
              status: "new",
            },
          ],
        });
      }
      if (url === "/goals") {
        return Promise.resolve({
          data: [{ id: "g1", metric: "views", target: 10000, current_value: 6420, progress_pct: 64.2 }],
        });
      }
      if (url === "/learning/plan") {
        return Promise.resolve({
          data: {
            title: "30-Day Personalized Creator Plan",
            tasks: [{ id: "t1", week: 1, task: "Tighten first 20 seconds", status: "pending" }],
          },
        });
      }
      if (url === "/experiments") {
        return Promise.resolve({
          data: [
            {
              id: "e1",
              hypothesis: "Shorter titles lift CTR",
              change: "Under 45 chars",
              status: "active",
              before: { sample_size: 6, median_views: 840 },
              caveat: "Control group uses untouched videos.",
            },
          ],
        });
      }
      if (url === "/calendar/items") {
        return Promise.resolve({
          data: [
            {
              id: "cal1",
              title: "Lighting Breakdown",
              platform: "youtube",
              scheduled_at: "2026-12-20T14:00:00Z",
              status: "planned",
            },
          ],
        });
      }
      if (url === "/reports") {
        return Promise.resolve({
          data: [
            {
              id: "rep1",
              period: "weekly",
              created_at: "2026-12-01T12:00:00Z",
              download_url: "/api/v1/reports/rep1/download?exp=999&sig=abc",
            },
          ],
        });
      }
      if (url?.startsWith("/benchmarks/")) {
        return Promise.reject(new Error("Feature disabled"));
      }
      if (url === "/auth/sessions") {
        return Promise.resolve({
          data: [
            {
              id: "sess1",
              user_agent: "Chrome Test",
              created_at: "2026-12-01T10:00:00Z",
              expires_at: "2026-12-31T10:00:00Z",
              revoked_at: null,
              is_current: true,
            },
          ],
        });
      }
      if (url === "/me/consents") {
        return Promise.resolve({
          data: [
            { type: "analytics_sync", granted: true, version: "v1.0", at: "2026-12-01T00:00:00Z" },
            { type: "model_training", granted: false, version: "v1.0", at: "2026-12-01T00:00:00Z" },
          ],
        });
      }
      return Promise.reject(new Error("Unauthorized"));
    }),
    post: vi.fn(),
    put: vi.fn(() => Promise.resolve({ data: [] })),
    patch: vi.fn(),
    delete: vi.fn(),
  },
}));

describe("App shell and M2 views", () => {
  it("renders landing preview with Demo data badge", async () => {
    window.history.pushState({}, "", "/");
    render(<App />);
    expect(screen.getByText(PRODUCT_NAME)).toBeInTheDocument();
    expect(
      screen.getByText("Understand your content. Grow with confidence.")
    ).toBeInTheDocument();
    expect(await screen.findByText("Demo data")).toBeInTheDocument();
  });

  it("renders login and signup tabs on /login", async () => {
    window.history.pushState({}, "", "/login");
    render(<App />);
    expect(await screen.findByText("Welcome back")).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Login" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Sign Up" })).toBeInTheDocument();
  });

  it("renders onboarding with TikTok marked Coming soon and skip button", async () => {
    window.history.pushState({}, "", "/onboarding");
    render(<App />);
    expect(await screen.findByText("Tell Us About Your Platform")).toBeInTheDocument();
    expect(screen.getByText("Coming soon")).toBeInTheDocument();
    expect(screen.getByText("Skip for now")).toBeInTheDocument();
  });

  it("renders connections page with CSV upload and metric availability", async () => {
    window.history.pushState({}, "", "/connections");
    render(<App />);
    expect(await screen.findByText("Connected Platforms")).toBeInTheDocument();
    expect(await screen.findByText("CSV Analytics Import")).toBeInTheDocument();
    expect(await screen.findByText("Platform Metric Availability")).toBeInTheDocument();
  });

  it("renders dashboard with full controls, forecast, weekly brief, and video retention drilldown", async () => {
    window.history.pushState({}, "", "/dashboard");
    render(<App />);
    expect(await screen.findByText(/Welcome back, Asha/)).toBeInTheDocument();
    expect(await screen.findByText("Views Overview")).toBeInTheDocument();
    expect(await screen.findByText("Channel Health & Forecast")).toBeInTheDocument();
    expect(await screen.findByText(/705–755/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Generate Weekly Brief/i }));
    expect(await screen.findByText("Weekly Brief: 6420 views recorded.")).toBeInTheDocument();

    fireEvent.click(screen.getByText("Lighting Test"));
    expect(await screen.findByText("Audience Retention Curve")).toBeInTheDocument();
    expect(await screen.findByText(/Steepest drop ~25% mark/)).toBeInTheDocument();
  });

  it("renders AI analytics with transparent health score and findings", async () => {
    globalThis.URL.createObjectURL = vi.fn(() => "blob:mock-chart");
    globalThis.URL.revokeObjectURL = vi.fn();

    window.history.pushState({}, "", "/analytics");
    render(<App />);
    expect(await screen.findByText("Channel Health Score")).toBeInTheDocument();
    expect(await screen.findByText("How is this calculated?")).toBeInTheDocument();
    expect(await screen.findByText("Upload gaps stretched recently.")).toBeInTheDocument();
  });

  it("renders AI assistant chat and recommendations page", async () => {
    window.history.pushState({}, "", "/assistant");
    render(<App />);
    expect(
      await screen.findByText(/Hi! I am your AI Creator Assistant/)
    ).toBeInTheDocument();
    expect(await screen.findByText("Why did my views change?")).toBeInTheDocument();
  });

  it("renders recommendations tabs and items", async () => {
    window.history.pushState({}, "", "/recommendations");
    render(<App />);
    expect(await screen.findByText("Personalized Recommendations")).toBeInTheDocument();
    expect(
      await screen.findByText("3 Mistakes Beginners Make With Camera Settings")
    ).toBeInTheDocument();
  });

  it("renders growth tracking goals and recommendation outcomes", async () => {
    window.history.pushState({}, "", "/growth");
    render(<App />);
    expect(await screen.findByText("Creator Goals")).toBeInTheDocument();
    expect(await screen.findByText("Recommendation Outcomes & Observed Changes")).toBeInTheDocument();
  });

  it("renders learning path and experiments lab", async () => {
    window.history.pushState({}, "", "/learning");
    render(<App />);
    expect(await screen.findByText("30-Day Personalized Creator Plan")).toBeInTheDocument();
    expect(await screen.findByText("Tighten first 20 seconds")).toBeInTheDocument();
  });

  it("renders experiment lab hypotheses", async () => {
    window.history.pushState({}, "", "/experiments");
    render(<App />);
    expect(await screen.findByText("Start a New Experiment")).toBeInTheDocument();
    expect(await screen.findByText("Shorter titles lift CTR")).toBeInTheDocument();
  });

  it("renders calendar, reports, and thumbnail readability analyser", async () => {
    window.history.pushState({}, "", "/reports");
    render(<App />);
    expect(await screen.findByText("PDF Performance Reports")).toBeInTheDocument();
    expect(await screen.findByText("Lighting Breakdown")).toBeInTheDocument();
    expect(await screen.findByText("Thumbnail Readability Analyser")).toBeInTheDocument();
  });

  it("renders landing page workflow pillars and honest data guarantees", async () => {
    window.history.pushState({}, "", "/");
    render(<App />);
    expect(await screen.findByText("One honest closed loop for creator growth")).toBeInTheDocument();
    expect(screen.getByText("Official OAuth Only")).toBeInTheDocument();
    expect(screen.getByText("Full Data Control")).toBeInTheDocument();
  });

  it("renders settings & security with 2FA, sessions, consents, and DELETE guard", async () => {
    window.history.pushState({}, "", "/settings");
    render(<App />);
    expect(await screen.findByText("Creator Profile")).toBeInTheDocument();
    expect(screen.getByText("Two-Factor Authentication (TOTP)")).toBeInTheDocument();
    expect(await screen.findByText(/Chrome Test/)).toBeInTheDocument();

    const deleteBtn = screen.getByRole("button", { name: /Permanently Delete Account/i });
    expect(deleteBtn).toBeDisabled();
    const confirmInput = screen.getByLabelText(/Type DELETE to confirm account deletion/i);
    fireEvent.change(confirmInput, { target: { value: "DELETE" } });
    expect(deleteBtn).not.toBeDisabled();
  });

  it("renders design-system showcase with core primitives and states", async () => {
    window.history.pushState({}, "", "/design-system");
    render(<App />);
    expect(await screen.findByText("CreatorLens AI Component Library")).toBeInTheDocument();
    expect(screen.getByText("Required UI States")).toBeInTheDocument();
    expect(screen.getByText("Custom SVG Illustrations")).toBeInTheDocument();
  });
});

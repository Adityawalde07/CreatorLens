import { render, screen } from "@testing-library/react";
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
      return Promise.reject(new Error("Unauthorized"));
    }),
    post: vi.fn(),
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
});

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
      return Promise.reject(new Error("Unauthorized"));
    }),
    post: vi.fn(),
  },
}));

describe("App shell and auth routing", () => {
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
});
